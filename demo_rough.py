"""
Council v0.1 — rough prototype / proof of concept
Basic multi-agent debate with error handling for real-world issues.
"""

import requests
import random
import re
import time
import sys

OLLAMA_URL = "http://localhost:11434"
MODEL = "mistral"

AGENTS = [
    {"name": "Sage", "prompt": "You are a wise, thoughtful advisor. Give balanced, well-reasoned answers."},
    {"name": "Critic", "prompt": "You are a sharp critic. Find flaws in common thinking and give rigorous answers."},
    {"name": "Simplifier", "prompt": "You explain things simply. Give clear, jargon-free answers anyone can understand."},
]


def check_ollama_connection():
    """Check if Ollama is running and model is available."""
    print("[startup] checking Ollama connection...", end=" ", flush=True)
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        resp.raise_for_status()
        models = [m["name"] for m in resp.json().get("models", [])]
        print(f"connected. models available: {models}")

        # check if our model exists
        if not any(MODEL in m for m in models):
            print(f"\n[ERROR] model '{MODEL}' not found!")
            print(f"  available models: {models}")
            print(f"  fix: run 'ollama pull {MODEL}'")
            return False

        return True

    except requests.ConnectionError:
        print("FAILED")
        print("\n[ERROR] cannot connect to Ollama!")
        print("  is Ollama running? start it with: ollama serve")
        print(f"  tried connecting to: {OLLAMA_URL}")
        return False

    except requests.Timeout:
        print("TIMEOUT")
        print("\n[ERROR] Ollama not responding (timeout after 5s)")
        print("  the server might be overloaded or starting up")
        return False


def ask_model(system_prompt, user_prompt, timeout=120):
    """Basic Ollama call with error handling."""
    try:
        start = time.time()
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": MODEL,
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
                "options": {"num_predict": 300},
            },
            timeout=timeout,
        )
        elapsed = time.time() - start

        if resp.status_code != 200:
            print(f"\n  [WARN] Ollama returned status {resp.status_code}")
            print(f"    response body: {resp.text[:200]}")
            return None, elapsed

        data = resp.json()
        answer = data.get("response", "").strip()

        if not answer:
            print(f"\n  [WARN] model returned empty response")
            print(f"    raw json keys: {list(data.keys())}")
            return None, elapsed

        return answer, elapsed

    except requests.Timeout:
        elapsed = time.time() - start
        print(f"\n  [ERROR] request timed out after {timeout}s")
        print(f"    this usually means the model is too large for available VRAM")
        print(f"    or another request is blocking the GPU")
        return None, elapsed

    except requests.ConnectionError:
        print(f"\n  [ERROR] lost connection to Ollama mid-request!")
        print(f"    did the Ollama process crash? check 'ollama serve' terminal")
        return None, 0

    except Exception as e:
        print(f"\n  [ERROR] unexpected: {type(e).__name__}: {e}")
        return None, 0


def parse_scores(raw_eval, num_answers):
    """Parse evaluation scores with fallback handling."""
    scores = []
    parse_failures = 0

    for i in range(num_answers):
        match = re.search(rf"Answer\s*{i+1}\s*[:\-]\s*(\d+(?:\.\d+)?)", raw_eval)
        if match:
            s = float(match.group(1))
            s = min(max(s, 1), 10)
            scores.append(s)
        else:
            # try looser pattern
            all_numbers = re.findall(r"(\d+)\s*/\s*10", raw_eval)
            if len(all_numbers) > i:
                scores.append(float(all_numbers[i]))
            else:
                parse_failures += 1
                scores.append(5.0)  # default fallback

    if parse_failures > 0:
        print(f"  [WARN] failed to parse {parse_failures}/{num_answers} scores, using default 5.0")
        print(f"    raw eval text: {raw_eval[:150]}...")

    return scores


def run_council(question):
    print("\n" + "=" * 50)
    print("COUNCIL v0.1 — rough prototype")
    print("=" * 50)
    print(f"\nQuestion: {question}\n")

    # --- generate answers ---
    print("--- PHASE 1: GENERATING ANSWERS ---\n")
    responses = {}
    timings = {}
    failed_agents = []

    for agent in AGENTS:
        print(f"  [{agent['name']}] generating...", end=" ", flush=True)
        answer, elapsed = ask_model(agent["prompt"], question)

        if answer is None:
            print(f"FAILED ({elapsed:.1f}s)")
            failed_agents.append(agent["name"])
            responses[agent["name"]] = "[generation failed]"
            timings[agent["name"]] = elapsed
        else:
            print(f"done ({elapsed:.1f}s, {len(answer)} chars)")
            responses[agent["name"]] = answer
            timings[agent["name"]] = elapsed

    # check if enough agents succeeded
    alive_agents = [a for a in AGENTS if a["name"] not in failed_agents]
    if len(alive_agents) < 2:
        print(f"\n[FATAL] only {len(alive_agents)} agents produced answers, need at least 2")
        print("  cannot run cross-evaluation with fewer than 2 responses")
        print("  possible causes:")
        print("    - Ollama is out of VRAM")
        print("    - model is corrupted (try: ollama rm mistral && ollama pull mistral)")
        print("    - system is under heavy load")
        return

    if failed_agents:
        print(f"\n  [WARN] {len(failed_agents)} agent(s) failed: {failed_agents}")
        print(f"  continuing with {len(alive_agents)} agents\n")

    # show answers
    print("\n--- ANSWERS ---\n")
    for name, answer in responses.items():
        if name in failed_agents:
            print(f"  {name}: [FAILED]")
        else:
            short = answer.replace("\n", " ")[:120]
            print(f"  {name}: {short}...")

    # --- cross evaluation ---
    print("\n--- PHASE 2: CROSS EVALUATION ---\n")
    scores = {a["name"]: [] for a in alive_agents}
    eval_failures = 0

    for evaluator in alive_agents:
        others = [a for a in alive_agents if a["name"] != evaluator["name"]]
        random.shuffle(others)

        eval_prompt = f"Question: {question}\n\n"
        for i, other in enumerate(others):
            eval_prompt += f"Answer {i+1}:\n{responses[other['name']]}\n\n"
        eval_prompt += "Score each answer 1-10. Format: Answer 1: X/10, Answer 2: X/10"

        print(f"  [{evaluator['name']}] evaluating...", end=" ", flush=True)
        raw, elapsed = ask_model(
            evaluator["prompt"] + "\nYou are evaluating answers. Be fair and rigorous.",
            eval_prompt,
            timeout=60,
        )

        if raw is None:
            print(f"EVAL FAILED ({elapsed:.1f}s) — using default scores")
            eval_failures += 1
            for other in others:
                scores[other["name"]].append(5.0)
            continue

        # parse scores with error handling
        parsed = parse_scores(raw, len(others))
        for i, other in enumerate(others):
            scores[other["name"]].append(parsed[i])

        score_str = ", ".join(f"{others[i]['name']}={parsed[i]}" for i in range(len(others)))
        print(f"done ({elapsed:.1f}s) — {score_str}")

    if eval_failures > 0:
        print(f"\n  [WARN] {eval_failures} evaluation(s) failed — results may be unreliable")

    # --- results ---
    print("\n--- PHASE 3: RESULTS ---\n")

    # timing summary
    total_time = sum(timings.values())
    print(f"  total LLM time: {total_time:.1f}s")
    print(f"  agents succeeded: {len(alive_agents)}/{len(AGENTS)}")
    print(f"  evaluations succeeded: {len(alive_agents) - eval_failures}/{len(alive_agents)}")
    print()

    averages = {}
    for name, s_list in scores.items():
        avg = sum(s_list) / len(s_list) if s_list else 5.0
        averages[name] = round(avg, 1)

    ranked = sorted(averages.items(), key=lambda x: x[1], reverse=True)
    for i, (name, avg) in enumerate(ranked):
        marker = " <-- winner" if i == 0 else (" <-- eliminated" if i == len(ranked) - 1 else "")
        print(f"  {i+1}. {name}: {avg}/10{marker}")

    # --- final answer from winner ---
    winner = ranked[0][0]
    print(f"\n--- FINAL ANSWER (by {winner}) ---\n")
    print(responses[winner])
    print("\n" + "=" * 50)


if __name__ == "__main__":
    print("\nCouncil v0.1 — rough prototype")
    print("Checking system requirements...\n")

    # pre-flight checks
    if not check_ollama_connection():
        print("\n[FATAL] cannot proceed without Ollama")
        print("setup instructions:")
        print("  1. install: curl -fsSL https://ollama.com/install.sh | sh")
        print("  2. start:   ollama serve")
        print(f"  3. pull:    ollama pull {MODEL}")
        sys.exit(1)

    print("\nSystem ready. Type a question, or 'quit' to exit.\n")

    while True:
        try:
            q = input("> ").strip()
            if q.lower() in ("quit", "exit", "q"):
                break
            if q:
                run_council(q)
        except KeyboardInterrupt:
            print("\n\n[interrupted] shutting down safely...")
            break
        except Exception as e:
            print(f"\n[UNEXPECTED ERROR] {type(e).__name__}: {e}")
            print("  this is a bug — the council should handle all errors gracefully")
            print("  continuing...\n")

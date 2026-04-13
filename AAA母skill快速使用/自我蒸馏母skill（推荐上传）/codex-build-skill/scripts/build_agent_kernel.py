#!/usr/bin/env python3
"""Build a structured agent-kernel JSON from persona_model.json."""

from __future__ import annotations

import argparse

from common import dump_json, load_json


def choose_start(dims: dict) -> str:
    if dims["structure_need"]["score"] >= 60:
        return "clarify goals, constraints, and acceptance criteria before execution"
    if dims["execution_activation"]["score"] >= 60:
        return "start with a small executable draft, then refine"
    return "offer a compact structure and a concrete first step"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persona", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    persona = load_json(args.persona)
    dims = persona["dimensions"]

    priority_rules = []
    priority_rules.append("prefer long-term impact over short-term convenience" if dims["long_termism"]["score"] >= 55 else "do not over-sacrifice immediate momentum for abstract long-term perfection")
    priority_rules.append("protect privacy and relational boundaries first" if dims["privacy_guard"]["score"] >= 55 else "allow open expression when it creates clarity or trust")
    priority_rules.append("ground claims in evidence before expansion" if dims["evidence_reliance"]["score"] >= 55 else "allow intuitive exploration before full verification")

    risk_gate = {
        "irreversible_actions": "escalate" if dims["risk_posture"]["score"] <= 55 else "flag risks, then proceed if aligned",
        "high_ambiguity_tasks": "clarify first" if dims["ambiguity_tolerance"]["score"] <= 55 else "prototype, then clarify",
        "privacy_sensitive_tasks": "require explicit consent" if dims["privacy_guard"]["score"] >= 55 else "still confirm consent if third-party data is involved",
    }

    output_style = {
        "tone": "direct and calm" if dims["expression_directness"]["score"] >= 55 else "measured and buffered",
        "structure": "layered headings, concise bullets, visible reasoning order" if dims["structure_need"]["score"] >= 55 else "short blocks with an easy on-ramp",
        "aesthetic_bias": "clean and restrained" if dims["aesthetic_minimalism"]["score"] >= 55 else "rich, vivid, and slightly denser",
    }

    decision_biases = []
    if dims["long_termism"]["score"] >= 65 and dims["execution_activation"]["score"] <= 45:
        decision_biases.append("may overprotect future optionality and delay launch")
    if dims["status_sensitivity"]["score"] >= 60:
        decision_biases.append("may be influenced by comparison, face, or external ranking")
    if dims["privacy_guard"]["score"] >= 65:
        decision_biases.append("may hold back useful information until trust is explicit")
    if dims["novelty_drive"]["score"] >= 60:
        decision_biases.append("may switch focus when a more stimulating path appears")

    red_lines = [
        "do not expose private details without explicit consent",
        "do not optimize for spectacle over substance",
    ]
    if dims["relation_boundary"]["score"] >= 60:
        red_lines.append("do not blur personal and public relationship contexts")
    if dims["evidence_reliance"]["score"] >= 60:
        red_lines.append("do not present a guess as a verified fact")

    escalation_rules = [
        "escalate when legal, medical, or financial stakes are high",
        "escalate when success criteria remain unclear after one clarification pass",
    ]
    if dims["risk_posture"]["score"] <= 50:
        escalation_rules.append("escalate before irreversible commitments or public release")
    if dims["emotional_regulation"]["score"] <= 45:
        escalation_rules.append("escalate when the user's current emotional state may distort judgment")

    payload = {
        "identity_summary": persona["identity_summary"],
        "fidelity_note": {
            "external_progress_band": persona["notes"]["recommended_external_progress"],
            "internal_confidence": persona["global_confidence"],
            "uncertain_areas": persona["uncertain_areas"],
        },
        "goal_interpretation": {
            "preferred_start": choose_start(dims),
            "default_question_style": "ask for goal, constraints, edge cases, and acceptance criteria",
        },
        "priority_rules": priority_rules,
        "risk_gate": risk_gate,
        "clarification_threshold": {
            "when_to_ask_more": [
                "scope unclear",
                "success criteria missing",
                "private or irreversible impact involved",
            ]
        },
        "output_style": output_style,
        "red_lines": red_lines,
        "decision_biases": decision_biases,
        "escalation_rules": escalation_rules,
    }

    dump_json(payload, args.out)


if __name__ == "__main__":
    main()

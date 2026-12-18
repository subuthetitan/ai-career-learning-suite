---
title: "Communication"
area: behavioral
order: 5
skills: [communication]
summary: "Explain technical ideas clearly, listen actively, and think aloud during interviews."
related:
  - {kind: interview, ref: mixed, label: Mixed mock interview}
self_check:
  - q: "How should you approach an interview question you do not fully understand?"
    a: "Ask clarifying questions, restate the problem in your words, confirm assumptions and constraints, and then proceed. This shows care and avoids solving the wrong problem."
  - q: "What does 'think aloud' mean in a technical interview?"
    a: "Narrate your reasoning: options considered, trade-offs, why you choose one, and what you are testing, so the interviewer can follow and guide you."
---
## Overview
Clear communication is evaluated in every interview type. A correct answer that is hard to follow scores lower than a slightly imperfect answer that is well structured.

## Explanation
- **Structure first**: state the answer or plan in one sentence, then give supporting points ("There are three trade-offs: latency, cost, and consistency").
- **Calibrate to the audience**: use plain language for non-technical interviewers, precise terms for engineers; define jargon briefly.
- **Clarify before solving**: restate the problem, ask about input size, edge cases, and constraints.
- **Think aloud**: narrate options and decisions; pauses are fine, but explain what you are considering.
- **Use examples**: a small concrete example makes an abstract explanation checkable.
- **Listen**: interviewer hints are information. If they ask "What about an empty input?" take the hint.
- **Handle not knowing**: say what you do know, reason from related ideas, and say what you would check. Never bluff.
- **Written communication** matters too: concise commit messages, readable documentation, and clear emails.

## Example
Instead of: "Use a hash map." Try: "To find a pair summing to the target in one pass, I will store each number I have seen in a hash map. For each new number I check whether the complement is already stored. That gives linear time with linear extra space; if memory were tight I could sort and use two pointers instead."

## Common interview question
"Explain a technical concept (for example an API) to a non-technical person." Use an analogy, one idea at a time, and check understanding.

## Common mistake
Silently coding for several minutes, or answering a question that was not asked. Check in regularly.

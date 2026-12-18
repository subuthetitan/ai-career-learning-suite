---
title: "CPU Scheduling"
area: os
order: 3
skills: [os]
summary: "Deciding which ready process runs next, and the trade-offs between algorithms."
related:
  - {kind: interview, ref: technical, label: Technical mock interview}
self_check:
  - q: "Why can shortest-job-first cause starvation, and how is it mitigated?"
    a: "A steady stream of short jobs keeps long jobs waiting forever. Aging gradually raises the priority of waiting jobs."
  - q: "What is the effect of a very small time quantum in round robin?"
    a: "Good responsiveness but frequent context switches, so a large share of CPU time is lost to switching overhead."
---
## Overview
When more processes are ready than there are CPUs, the scheduler picks which runs and for how long. Goals conflict: high CPU utilisation, high throughput, low turnaround and waiting time, low response time, and fairness.

## Explanation
- **FCFS**: simple; the *convoy effect* makes short jobs wait behind a long one.
- **SJF / SRTF**: minimises average waiting time but needs burst-time prediction and can starve long jobs. SRTF is the preemptive version.
- **Round robin**: each process gets a quantum, then goes to the back of the queue; fair and responsive. Quantum should be larger than a context switch but short enough for interactivity.
- **Priority scheduling**: higher priority first, with aging to prevent starvation.
- **Multilevel feedback queues**: several queues with different quanta; a process that uses its whole quantum drops a level, while interactive processes stay high. Approximates SJF without knowing burst times.
- **Metrics**: turnaround = completion - arrival; waiting = turnaround - burst; response = first run - arrival.

## Example
Three jobs arrive together with bursts 8, 2 and 3. FCFS order gives waiting times 0, 8, 10 (average 6). SJF order (2, 3, 8) gives 0, 2, 5 (average 2.33).

## Common interview question
"Which algorithm would you use for an interactive desktop OS, and why?" A multilevel feedback queue: it favours short interactive bursts for responsiveness and still gives CPU-bound jobs a share.

## Common mistake
Mixing up waiting time and turnaround time, and ignoring arrival times when hand-simulating a schedule.

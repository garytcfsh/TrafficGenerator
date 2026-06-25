# Traffic Generator Requirements

## Goal
Build a Python client/server tool that can simulate time-varying network traffic patterns from a CSV file.

## Input CSV
Example:

second,target_mbps
1,30
2,40
3,50
4,60
5,unlimited
6,unlimited
7,unlimited
8,60
9,50
10,40
11,30
12,20
13,20
14,20
15,20
16,10
17,0
18,0

## Requirements
- Read traffic profiles from CSV
- Support per-second target bandwidth values
- Support numeric Mbps values
- Support `unlimited`
- Support `0` Mbps
- Use a client/server model
- Measure actual throughput per second
- Output per-second actual throughput
- Be easy to extend later for:
  - multiple flows
  - priority-based bandwidth allocation
  - different traffic patterns
  - result export to CSV
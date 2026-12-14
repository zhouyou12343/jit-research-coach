# Check RISC-V vector addition against a four-lane GPU model

As of | Deadline | Feasibility | Mastered | Reviews due
--- | --- | --- | --- | ---
2026-12-14 | 2026-12-28 | FEASIBLE | 44.4% | 2

7 h remaining / 7.8 h available.

Solid arrows mark prerequisites. Dotted lines group topics. Amber outlines flag reviews due.

```mermaid
flowchart TD
    classDef foundation fill:#eff6ff,stroke:#4474bb,color:#172554
    classDef blackbox fill:#f5f3ff,stroke:#7654bc,color:#43237a,stroke-dasharray:5 3
    classDef mastered fill:#d1fae5,color:#064e3b
    classDef in_progress fill:#cbe7ff,color:#103f79,stroke-width:3px
    classDef due_review stroke:#d97706,stroke-width:4px
    n0["Fix a six-element input · foundation · mastered · review due"]
    class n0 foundation
    class n0 mastered
    class n0 due_review
    n1["Calculate the expected sums · foundation · mastered"]
    class n1 foundation
    class n1 mastered
    n2["Map indices to four lanes · foundation · mastered"]
    class n2 foundation
    class n2 mastered
    n3["Predict active lane masks · foundation · mastered · review due"]
    class n3 foundation
    class n3 mastered
    class n3 due_review
    n4["Decode RISC-V output stores · blackbox · in progress"]
    class n4 blackbox
    class n4 in_progress
    n5["Run two simulated batches · blackbox · todo"]
    class n5 blackbox
    n6["Define the comparison key · foundation · todo"]
    class n6 foundation
    n7["Find the first mismatched write · foundation · locked"]
    class n7 foundation
    n8["Annotate the partial batch · blackbox · locked"]
    class n8 blackbox
    n0 --> n1
    n0 --> n2
    n2 --> n3
    n0 -.-> n4
    n1 --> n4
    n2 -.-> n5
    n3 --> n5
    n1 --> n6
    n3 --> n6
    n4 --> n7
    n5 --> n7
    n6 --> n7
    n6 -.-> n8
    n7 --> n8
```

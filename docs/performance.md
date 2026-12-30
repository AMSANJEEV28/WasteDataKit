# Performance and scaling

The following single-seed development run used the synthetic scale protocol on a Linux x86-64 worker reporting an AMD EPYC 7763 processor and nine available logical CPUs. The 100,000-row source grew to 105,000 rows after duplication.

| Measured operation | Elapsed seconds | Peak traced MB |
| --- | ---: | ---: |
| Source profile | 59.58 | 168.78 |
| Schema matching | 0.12 | 0.12 |
| Material dictionary | 0.34 | 3.10 |
| Unit processing | 6.25 | 64.53 |
| Default pipeline | 141.58 | 482.62 |
| Protected CSV export | 17.29 | 58.82 |

These timings include Python allocation tracing, exclude generation and describe separate operations on an artificial table. The measurement predates final replay and export safeguards. It does not measure total process memory, optional model fitting, every geometry operation or browser rendering.

Input, source snapshot, working table and history coexist. CSV batches reduce parser batch size only. Keep the GUI preview bounded. Use the CLI for larger runs. Split by independent observation groups only when cross-partition duplicates and temporal history have been addressed. Near matching has a maximum block and DBSCAN has a group-size guard. Check skip reasons.

Rerun `wdk benchmark --config benchmarks/scale.yaml --output outputs/my-scale` on the target hardware. Record native memory externally before planning capacity.

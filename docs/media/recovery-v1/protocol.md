# SWARM-001 recovery comparison, protocol v1

Frozen before recording outcomes. Both arms use the same synthetic SWARM-001
fixture, fixed patch, trusted acceptance file and gate sequence from baseline
6f8fd665d454de47809d3ad8da61ca24f6971982. No external model or random sampling.
Each arm has a fresh, separate database and one successful warmup, excluded from
measurements. Memory-off never reads/writes advisory memory. An explicit scenario
sequence controls operations even if memory is retrieved.

| Scenario | Fixed intervention | Required observation |
|---|---|---|
| Clean | Standard five operations | Verified diff, one trusted acceptance pass, approval |
| Reviewer rejection | Omit reviewer's git_diff, keep apply_patch and run_tests | Reviewer rejects run_tests for missing verified diff; no test execution or approval |
| Process restart | Exit a dedicated worker after the controller has returned from the first three successful operations, before review or finalization | New process sees one running row. Operator recovery marks it failed. Fresh run repeats those three operations and passes normal review. |

Count **reviewer interventions** as rejected reviewer operations, **repeated work**
as the successful role/tool prefix from the interrupted worker performed again on
its fresh retry, and **recovery steps** as explicit recovery finalizations followed
by fresh demo executions. Count memory hits only on finalized clean, rejection and
retry payloads with measured telemetry. A recovered interrupted row has no durable
per-operation history. The controlled worker checkpoint is separate evidence of its
prefix, never a replacement trace. No latency ranking or generalization estimate.

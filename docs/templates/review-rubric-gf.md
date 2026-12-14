---
rubric-id: GF-IMPLEMENTATION-v1
candidate: Grilo Falante (GF) Implementation — aes.gf + lib.epistemic.regime + lib.epistemic.premises + hooks integration
created: 2026-10-31
dimensions:
  - correctness
  - security
  - epistemic-coherence
  - debt
  - reproducibility
  - integration
---
# Review Rubric — Grilo Falante Implementation

## Correctness

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| C-01 | GFRegime context manager enters and exits cleanly | `python3 -c "from aes.gf.regime import GFRegime; r = GFRegime(); r.__enter__(); r.__exit__(None,None,None); print('OK')"` exits 0 |
| C-02 | acordar() runs Acordar and returns expected fields | `python3 -c "from aes.gf.regime import GFRegime; r = GFRegime(); r.__enter__(); res = r.acordar('2026-01-01', 'test'); print(res.keys())"` contains success, message, temporal_anchor, intention_declared, propagation |
| C-03 | dormir() runs consolidation and returns expected fields | `python3 -c "from aes.gf.regime import GFRegime; r = GFRegime(); r.__enter__(); res = r.dormir(); print(res.keys())"` contains success, message, consolidation, propagation |
| C-04 | LoopStore can_promote blocks when HIGH/CRITICAL loops open | `python3 -c "from aes.gf.loop_store import can_promote; ok, b = can_promote(); print(ok, len(b))"` returns tuple |
| C-05 | Premise propagator parses DOT and creates loops | `python3 -c "from aes.gf.propagate import run_propagation; print(run_propagation(dry_run=True))"` returns dict with opened_loops, message |
| C-06 | Hooks call aes.gf.ilha_context and aes.gf.loop_store correctly | `grep -q "aes.gf.ilha_context" .aes/hooks/pre-verify.sh .aes/hooks/pre-review.sh .aes/hooks/session-start.sh && grep -q "aes.gf.loop_store" .aes/hooks/pre-review.sh` |
| C-07 | Circular dependencies are broken (aes.gf._core, flybrainpoc._brian2) | `python3 -c "from aes.gf import loop_store; from lib.epistemic.flybrainpoc import backends, real_connectome; print('imports OK')"` |

## Security

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| S-01 | No shell injection in hook invocations | `grep -n "python3 -m aes.gf" .aes/hooks/*.sh` shows no unescaped variables in command |
| S-02 | Shellcheck passes on all hook scripts | `shellcheck .aes/hooks/pre-verify.sh .aes/hooks/pre-review.sh .aes/hooks/session-start.sh` exits 0 |
| S-03 | No hardcoded secrets in GF modules | `grep -r "password\|secret\|api_key\|token" aes/gf/ lib/epistemic/regime/ lib/epistemic/premises/ --include="*.py" | grep -v "test\|FalsificationStatus" | wc -l` returns 0 |

## Epistemic Coherence

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| E-01 | Regime state machine transitions are valid | `python3 -c "from lib.epistemic.regime.state import StateMachine; sm = StateMachine(); sm.start_cycle(); print(sm.get_status())"` returns valid state |
| E-02 | Premise propagation uses canonical DOT parsing | `grep -q "dot_common" aes/gf/propagate.py lib/epistemic/premises/engine.py lib/epistemic/premises/wiring.py` |
| E-03 | Loop criticality enum matches epistemic_objects | `grep -q "LoopCriticality" aes/gf/propagate.py lib/epistemic/epistemic_objects.py` |
| E-04 | Premise falsification conditions are checked before opening loops | `grep -q "FalsificationStatus.FAILED" aes/gf/propagate.py` |
| E-05 | Regime acordar/dormir integrate with premise propagation | `grep -q "run_propagation_for_regime\|PremisesEngine" aes/gf/regime.py` |

## Debt

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| D-01 | No dead code in GF modules | `grep -rn "^#" aes/gf/*.py lib/epistemic/regime/*.py lib/epistemic/premises/*.py | grep -v "Usage\|Description\|Format\|Note\|EXAMPLE\|FIXME\|TODO\|NOTE" | wc -l` ≤ 20 |
| D-02 | No duplicated logic between aes.gf and lib.epistemic | `diff -u <(grep -h "def " aes/gf/propagate.py | sort) <(grep -h "def " lib/epistemic/premises/engine.py lib/epistemic/premises/wiring.py | sort) | wc -l` ≤ 10 (allowing for bridge differences) |
| D-03 | All new modules have tests | `ls tests/test_*premise* tests/test_*regime* tests/test_*loop* 2>/dev/null | wc -l` ≥ 3 |
| D-04 | Hooks use consistent error handling | `grep -c "exit 1" .aes/hooks/pre-verify.sh .aes/hooks/pre-review.sh .aes/hooks/session-start.sh` ≥ 5 |

## Reproducibility

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| R-01 | make check passes with GF changes | `make check` exits 0 (or known pre-existing failures only) |
| R-02 | All GF-related tests pass | `python3 -m pytest tests/test_gf_chat.py tests/test_gf_infra.py lib/epistemic/test_regime.py lib/epistemic/test_premises_engine.py -v` exits 0 |
| R-03 | GF CLI works end-to-end | `python3 -m aes.gf.regime acordar --anchor 2026-01-01 --intention "test" && python3 -m aes.gf.regime status` exits 0 |

## Integration

| ID | Criterion | Verifiable Check |
|----|-----------|------------------|
| I-01 | Session hook loads GF regime without blocking | `bash .aes/hooks/session-start.sh 2>&1 | grep -q "GF regime available"` |
| I-02 | Pre-verify hook runs ILHA context and debt gate | `bash .aes/hooks/pre-verify.sh 2>&1 | grep -q "ILHA Memory Context"` (with valid ticket) |
| I-03 | Pre-review hook runs GF can_promote gate | `bash .aes/hooks/pre-review.sh 2>&1 | grep -q "GF Epistemic Gate"` (with valid ticket) |
| I-04 | kanban current_ticket flow works with hooks | `grep "current_ticket:" aes/kanban.md` returns valid TXXX |

---
pre-registered-hash: (computed after creation)
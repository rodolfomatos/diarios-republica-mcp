#!/bin/bash
# Pre-verify hook for AES
# Confirms build phase is complete before verification starts

# Auto-configure my-brain gate (tolerate failure — never abort the hook)
if [[ -f "scripts/my-brain-auto-config.sh" ]]; then
	. scripts/my-brain-auto-config.sh || echo "  Warning: my-brain auto-config failed — continuing"
fi

echo "Running pre-verify checks..."

# Check if we're in an AES project
if [ ! -f "aes/kanban.md" ]; then
	echo "Error: Not in an AES project (missing aes/kanban.md)"
	exit 1
fi

# Get current ticket from kanban
CURRENT_TICKET=$(grep "current_ticket:" aes/kanban.md | awk '{print $2}' | head -1)
if [ -z "$CURRENT_TICKET" ]; then
	echo "Error: No current_ticket found in aes/kanban.md"
	exit 1
fi

# ILHA context — inject active memory islands BEFORE any gate can exit.
# T367 (UTILIZADOR-003): this diagnostic used to run after the build-file
# check, so a missing/incomplete build file exited first and the operator
# lost the entire ILHA context — the one thing that explains the failure.
echo ""
echo "=================================================="
echo "  PRE-VERIFY: ILHA Memory Context"
echo "=================================================="
python3 -m aes.gf.ilha_context --tarefa "$CURRENT_TICKET" 2>&1 || echo "  (ILHA context unavailable)"
echo "=================================================="
echo ""

# Check for build file
BUILD_FILE="aes/tickets/${CURRENT_TICKET}-build.md"
if [ ! -f "$BUILD_FILE" ]; then
	echo "Error: Build file not found: $BUILD_FILE"
	echo "Please run '/aes-build' before verifying."
	exit 1
fi

# Check if build is done
if ! grep -q "status: done" "$BUILD_FILE"; then
	echo "Error: Build phase not complete (status != done) in $BUILD_FILE"
	exit 1
fi

# Load wake context for current ticket
echo ""
echo "=================================================="
echo "  PRE-VERIFY: Loading context via make wake"
echo "=================================================="
make wake TICKET="$CURRENT_TICKET" 2>&1 || echo "  Warning: make wake failed — continuing without context"
echo "=================================================="
echo ""

# Gate aggregation (T367): a failing debt gate used to `exit 1` here, so the
# AC/Evidence gate never ran. The operator saw one failure and fixed it, then
# discovered a second one on the next run. Both gates now always execute.
GATE_FAILED=0

# Epistemic debt gate
echo ""
echo "=================================================="
echo "  PRE-VERIFY: Epistemic Debt Gate (make debt-gate)"
echo "=================================================="
if make debt-gate 2>&1; then
	echo "  Epistemic debt gate: PASSED"
else
	scripts/gate-blocks.sh log debt-gate "$CURRENT_TICKET" 2>/dev/null || true
	echo "  Epistemic debt gate: FAILED — thresholds exceeded"
	GATE_FAILED=1
fi
echo "=================================================="
echo ""

# T291: mechanized pre-verify gate — verify.md must carry ACs + evidence
echo ""
echo "=================================================="
echo "  PRE-VERIFY: AC/Evidence Gate (make verify-ac-evidence)"
echo "=================================================="
if make verify-ac-evidence TICKET="$CURRENT_TICKET" 2>&1; then
	echo "  AC/Evidence gate: PASSED"
else
	scripts/gate-blocks.sh log verify-ac-evidence "$CURRENT_TICKET" 2>/dev/null || true
	echo "  AC/Evidence gate: FAILED — add acceptance criteria + evidence to ${CURRENT_TICKET}-verify.md"
	GATE_FAILED=1
fi
echo "=================================================="
echo ""

if [ "$GATE_FAILED" -ne 0 ]; then
	echo "Pre-verify checks FAILED — see gate output above."
	exit 1
fi
echo "Pre-verify checks passed."
exit 0

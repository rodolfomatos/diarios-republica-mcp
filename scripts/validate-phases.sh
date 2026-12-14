#!/usr/bin/env bash
# AES Phase Evidence Validator
# Enforces strict I/O Contract: every phase artifact must exist and be marked done
# in strict sequential order (Plan → Build → Verify → Review → Learn) before
# the next phase can proceed.
#
# Usage:
#   ./scripts/validate-phases.sh              # reads current_ticket from kanban
#   ./scripts/validate-phases.sh T001         # explicit ticket
#   ./scripts/validate-phases.sh --strict     # fails on any violation
#   ./scripts/validate-phases.sh T001 --strict
#
# Exit codes:
#   0 = all phases valid and complete
#   1 = validation failed (phase missing, out of order, not done, etc.)
#   2 = usage/error

set -euo pipefail

STRICT=0
TICKET=""

while [[ $# -gt 0 ]]; do
	case $1 in
	--strict)
		STRICT=1
		shift
		;;
	-*)
		echo "ERROR: Unknown option: $1" >&2
		exit 2
		;;
	*)
		TICKET="$1"
		shift
		;;
	esac
done

PROJECT_ROOT="${PROJECT_ROOT:-$(pwd)}"

if [ ! -f "$PROJECT_ROOT/aes/kanban.md" ]; then
	echo "ℹ️  No AES project context (aes/kanban.md not found). Skipping phase validation."
	exit 0
fi

if [ -z "$TICKET" ]; then
	TICKET=$(grep "current_ticket:" "$PROJECT_ROOT/aes/kanban.md" | awk '{print $2}' | head -1)
fi

if [ -z "$TICKET" ]; then
	echo "ℹ️  No current ticket in kanban. Skipping phase validation."
	exit 0
fi

# Skip validation for sentinel value
if [ "$TICKET" = "none" ]; then
	echo "ℹ️  No current ticket (sentinel 'none'). Skipping phase validation."
	exit 0
fi

# Respect ticket status: a pending ticket has not started any phase, so no
# phase files are required yet (mirrors check-aes-coverage.sh gate logic).
TICKET_FILE=$(ls "${PROJECT_ROOT}/aes/tickets/"${TICKET}-*.md 2>/dev/null | while read -r f; do
	base=$(basename "$f")
	case "$base" in
	"${TICKET}-plan.md" | "${TICKET}-build.md" | "${TICKET}-verify.md" | "${TICKET}-review.md" | "${TICKET}-learn.md")
		continue
		;;
	*)
		echo "$f"
		break
		;;
	esac
done | head -1)
if [ -n "$TICKET_FILE" ] && [ -f "$TICKET_FILE" ]; then
	TICKET_STATUS=$(grep -oP '^status:\s*\K\S+' "$TICKET_FILE" | head -1)
	if [ "$TICKET_STATUS" = "pending" ]; then
		echo "ℹ️  Ticket $TICKET is pending — no phase files required yet."
		exit 0
	fi
fi

echo "🔗 Validating I/O Contract for $TICKET..."

PHASE_ORDER=("plan" "build" "verify" "review" "learn")
PHASE_COUNT=${#PHASE_ORDER[@]}

# Track validation state
prev_phase_done=1 # Before first phase, conceptually "done"
validation_failed=0
phase_statuses=()

echo "   Validating phase sequence: ${PHASE_ORDER[*]}"
echo ""

for i in "${!PHASE_ORDER[@]}"; do
	phase="${PHASE_ORDER[$i]}"
	FILE="$PROJECT_ROOT/aes/tickets/${TICKET}-${phase}.md"
	phase_idx=$((i + 1))

	# Check if phase file exists
	if [ ! -f "$FILE" ]; then
		echo "   ❌ Phase $phase ($phase_idx/$PHASE_COUNT): MISSING — file not found: $FILE"
		if [ "$STRICT" -eq 1 ]; then
			echo "   💥 STRICT MODE: Missing phase artifact is a hard failure"
			exit 1
		else
			echo "   ⚠️  Non-strict mode: recording violation but continuing"
			validation_failed=1
		fi
		phase_statuses+=("MISSING")
		continue
	fi

	# File exists, check status
	status="unknown"
	if grep -q "status: done" "$FILE" 2>/dev/null; then
		status="done"
	elif grep -q "status: in-progress" "$FILE" 2>/dev/null; then
		status="in-progress"
	elif grep -q "status: blocked" "$FILE" 2>/dev/null; then
		status="blocked"
	elif grep -q "status: pending" "$FILE" 2>/dev/null; then
		status="pending"
	else
		status="unknown"
	fi

	# Guard: a phase marked done must carry corresponding evidence.
	# Without evidence, "done" is false compliance (SD-REFLEX-006).
	if [ "$status" = "done" ]; then
		case "$phase" in
			plan)
				if ! grep -qiE "\[ \]|\[x\]|Acceptance Criteria|AC" "$FILE" 2>/dev/null; then
					echo "   ❌ Phase $phase ($FILE): status=done but no Acceptance Criteria evidence"
					validation_failed=1
				fi
				;;
			build)
				if ! grep -qiE "^## Diffstory|^### O que mudou" "$FILE" 2>/dev/null; then
					echo "   ❌ Phase $phase ($FILE): status=done but no Diffstory evidence"
					validation_failed=1
				fi
				;;
			verify)
				if ! grep -qE "^verdict:\s*pass" "$FILE" 2>/dev/null; then
					echo "   ❌ Phase $phase ($FILE): status=done but no verdict: pass evidence"
					validation_failed=1
				fi
				;;
			review)
				if ! grep -qiE "hostile|adversarial|PASS|REJECT|CONDITION" "$FILE" 2>/dev/null; then
					echo "   ❌ Phase $phase ($FILE): status=done but no review evidence"
					validation_failed=1
				fi
				;;
			learn)
				if ! grep -qiE "Feynman|reflex|aprendizagem|learning" "$FILE" 2>/dev/null; then
					echo "   ❌ Phase $phase ($FILE): status=done but no learning evidence"
					validation_failed=1
				fi
				;;
		esac
	fi

	# Validate phase ordering: a phase can only be "started" if all previous are done
	if [ "$prev_phase_done" -eq 0 ] && [ "$status" != "unknown" ] && [ "$status" != "pending" ]; then
		echo "   ❌ Phase $phase ($phase_idx/$PHASE_COUNT): OUT OF ORDER — previous phase not done"
		echo "      Previous phase must be 'done' before this phase can start"
		validation_failed=1
		if [ "$STRICT" -eq 1 ]; then
			exit 1
		fi
	fi

	# Track phase status
	phase_statuses+=("$status")

	# Update tracking
	if [ "$status" = "done" ]; then
		echo "   ✅ Phase $phase ($phase_idx/$PHASE_COUNT): DONE"
		prev_phase_done=1
	elif [ "$status" = "in-progress" ] || [ "$status" = "blocked" ] || [ "$status" = "pending" ]; then
		echo "   ⏳ Phase $phase ($phase_idx/$PHASE_COUNT): $status (started)"
		prev_phase_done=0
	else
		echo "   ⚠️  Phase $phase ($phase_idx/$PHASE_COUNT): UNKNOWN status"
		prev_phase_done=0
		if [ "$STRICT" -eq 1 ]; then
			exit 1
		fi
	fi
done

echo ""

# Final validation
if [ "$STRICT" -eq 1 ]; then
	# In strict mode: ALL phases must exist and be "done"
	all_done=1
	for status in "${phase_statuses[@]}"; do
		if [ "$status" != "done" ]; then
			all_done=0
			break
		fi
	done

	if [ "$all_done" -eq 0 ]; then
		echo "💥 STRICT MODE: Not all phases are 'done'"
		for i in "${!PHASE_ORDER[@]}"; do
			echo "   Phase ${PHASE_ORDER[$i]}: ${phase_statuses[$i]}"
		done
		exit 1
	fi

	echo "✅ All $PHASE_COUNT phases complete and marked 'done' for $TICKET"

	# ── Critical Thinking Check (Wright model) ──
	# Before allowing a ticket to be fully done, validate that the 5
	# critical thinking stages are documented (for design/fix/feature types).
	CRITICAL_CHECK="$PROJECT_ROOT/scripts/critical-thinking-check.sh"
	if [ -x "$CRITICAL_CHECK" ]; then
		# Pass the main ticket file path (not just the ID) to avoid ambiguity
		# when multiple files share the same ticket number prefix.
		TICKET_MAIN_FILE=""
		for f in "$PROJECT_ROOT/aes/tickets/"${TICKET}-*.md; do
			[ -f "$f" ] || continue
			base=$(basename "$f")
			# Pular ficheiros de fase (plan, build, verify, review, learn)
			case "$base" in
			"${TICKET}-plan.md"|"${TICKET}-build.md"|"${TICKET}-verify.md"|"${TICKET}-review.md"|"${TICKET}-learn.md")
				continue ;;
			esac
			# Verificar se o frontmatter tem ticket: T034 exatamente
			if head -1 "$f" 2>/dev/null | grep -q '^---$'; then
				FM_TICKET=$(awk '/^---$/{c++} c==1 && !/^---$/' "$f" 2>/dev/null | grep -m1 '^ticket:' | sed 's/^ticket:[[:space:]]*//' | tr -d '"' | xargs)
				if [ "$FM_TICKET" = "$TICKET" ]; then
					# Se já temos um candidato, escolher o com o nome mais longo (mais específico)
					if [ -z "$TICKET_MAIN_FILE" ] || [ "${#f}" -gt "${#TICKET_MAIN_FILE}" ]; then
						TICKET_MAIN_FILE="$f"
					fi
				fi
			fi
		done
		if [ -n "$TICKET_MAIN_FILE" ]; then
			echo ""
			echo "   Running critical thinking check..."
			if ! "$CRITICAL_CHECK" --file "$TICKET_MAIN_FILE"; then
				echo "   💥 STRICT MODE: Critical thinking check failed for $TICKET"
				echo "      Fill in evidence_sources, assumptions, perspectives, alternatives, implications"
				echo "      See docs/CRITICAL_THINKING.md for guidance."
				exit 1
			fi
		fi
	fi

	exit 0
else
	# Non-strict: report violations but don't fail unless structural
	if [ "$validation_failed" -eq 1 ]; then
		echo "⚠️  Phase validation has violations (non-strict mode)"
		for i in "${!PHASE_ORDER[@]}"; do
			echo "   Phase ${PHASE_ORDER[$i]}: ${phase_statuses[$i]}"
		done
		exit 1
	else
		echo "✅ Phase validation passed (non-strict mode)"
		exit 0
	fi
fi

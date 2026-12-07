"""Offline consistency guards for command text, not proof of runtime execution."""

import ast
import json
import re
import unittest
from fnmatch import fnmatchcase
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]


def text(path: str) -> str:
    return " ".join((ROOT / path).read_text().split())


def eligibility_transitions() -> dict[str, tuple[str, str, str]]:
    """Decode the command's classification table, not a product/runtime controller."""
    section = (ROOT / ".kilo/command/loop.md").read_text().split(
        "## Post-Selection Eligibility Revalidation", 1
    )[1].split("## IMPLEMENT", 1)[0]
    rows: dict[str, tuple[str, str, str]] = {}
    for line in section.splitlines():
        if not line.startswith("| "):
            continue
        cells = tuple(cell.strip() for cell in line.strip("|").split("|"))
        if cells[0] in ("Evidence Class", "---"):
            continue
        if len(cells) != 4 or cells[0] in rows:
            raise AssertionError("classification rows must be unique four-column rules")
        rows[cells[0]] = (cells[1], cells[2], cells[3])
    return rows


def dependency_assessments() -> dict[str, tuple[str, str, str]]:
    """Decode normative dependency actions, not synthetic orchestration behavior."""
    section = (ROOT / ".kilo/command/loop.md").read_text().split(
        "## Dependency Evidence Before Inactivity", 1
    )[1].split("## Post-Selection Eligibility Revalidation", 1)[0]
    rows: dict[str, tuple[str, str, str]] = {}
    for line in section.splitlines():
        if not line.startswith("| "):
            continue
        cells = tuple(cell.strip() for cell in line.strip("|").split("|"))
        if cells[0] in ("Evidence Case", "---"):
            continue
        if len(cells) != 4 or cells[0] in rows:
            raise AssertionError("dependency rows must be unique four-column rules")
        rows[cells[0]] = (cells[1], cells[2], cells[3])
    return rows


class WorkflowContractTests(unittest.TestCase):
    def test_full_queue_dependency_recovery_is_loop_only_not_standalone_authority(self) -> None:
        for path in (".kilo/rules/10-task-system.md", ".kilo/rules/35-technical-recovery.md"):
            with self.subTest(path=path):
                contract = text(path)
                self.assertIn("For an explicit owner `/loop` invocation only: Before WAIT", contract)
                self.assertIn("Standalone implementation, finish and review retain", contract)
                self.assertIn("selected-issue/PR-local evidence recovery", contract)
                self.assertIn("no unrelated full-queue inspection authority", contract)
        authority = text(".kilo/rules/20-forgejo-mcp.md")
        self.assertIn("Do not list all repositories, issues, PRs", authority)
        self.assertIn("explicit owner `/loop` exception", authority)

    def test_technical_recovery_progress_is_not_a_terminal_handoff(self) -> None:
        for path in (".kilo/command/loop.md", ".kilo/rules/35-technical-recovery.md"):
            with self.subTest(path=path):
                contract = text(path)
                self.assertIn("Technical-recovery progress narration is NONTERMINAL", contract)
                self.assertIn("not an owner handoff", contract)
        loop = text(".kilo/command/loop.md")
        self.assertIn("same primary context after recovery", loop)
        self.assertIn("Only the legitimate terminal contracts below end the invocation", loop)
        self.assertIn("all review, currentness and acceptance gates still apply", loop)
        recovery = text(".kilo/rules/35-technical-recovery.md")
        self.assertIn("recover durable logs/exit status before a diagnosed rerun", recovery)
        self.assertIn("never launch duplicate validation processes", recovery)
        self.assertIn("or claim an unobserved PASS", recovery)

    def test_integrated_mi15_reaches_open_router185_before_router176(self) -> None:
        # MI #15 accepted; #176 requires unfinished #185. Its eligibility, not
        # its open status, determines whether SELECT can reach the predecessor.
        self.assertEqual(
            dependency_assessments()["unfinished_same_repository_predecessor"],
            ("ASSESS_PREDECESSOR", "SELECT", "eligible_predecessor_uses_existing_order"),
        )
        loop = text(".kilo/command/loop.md")
        self.assertIn("Traverse required dependency edges backward", loop)
        self.assertIn("earliest currently actionable task or an externally controlled prerequisite", loop)
        self.assertIn("Evaluate each unfinished same-repository predecessor's own eligibility", loop)
        self.assertIn("open state alone is not a blocker", loop)
        self.assertIn("existing priority/required-ordering/age rules", loop)

    def test_router185_external_gate_does_not_terminate_unrelated_work(self) -> None:
        self.assertEqual(
            dependency_assessments()["verified_absent_external_producer"],
            ("GATED", "SELECT", "affected_issues_only"),
        )
        loop = text(".kilo/command/loop.md")
        self.assertIn("gates only affected issues", loop)
        self.assertIn("continue assessing unrelated verified eligible work", loop)
        self.assertIn("Issue-local ineligibility is not absence of executable work", loop)
        self.assertIn("These checks do not permit skipping a started delivery", loop)

    def test_mi19_installed_acceptance_is_not_router176_implementation_gate(self) -> None:
        self.assertEqual(
            dependency_assessments()["downstream_acceptance_without_implementation_gate"],
            ("ACCEPTANCE_OPEN", "CONTINUE_ASSESSMENT", "preserve_final_acceptance"),
        )
        loop = text(".kilo/command/loop.md")
        self.assertIn("remain final acceptance gates", loop)
        self.assertIn("without explicit canonical evidence assigning that stage", loop)
        self.assertIn("without moving it earlier or inventing an acceptance waiver", loop)

    def test_changed_producer_contract_invalidates_cached_eligibility_not_history(self) -> None:
        self.assertEqual(
            dependency_assessments()["changed_producer_revision_or_contract"],
            ("REVALIDATE", "VERIFY_EVIDENCE", "retain_history_not_cached_gate"),
        )
        loop = text(".kilo/command/loop.md")
        self.assertIn("Reassess cached gates whenever a producer revision or contract changes", loop)
        self.assertIn("retain history/counters, not stale eligibility", loop)
        self.assertIn("not Git commits or closed status alone", loop)

    def test_missing_producer_evidence_is_unverified_not_fabricated_absence(self) -> None:
        self.assertEqual(
            dependency_assessments()["missing_canonical_evidence"],
            ("UNVERIFIED", "VERIFY_EVIDENCE", "continue_other_verified_eligible"),
        )
        self.assertEqual(
            eligibility_transitions()["unverified_eligibility"],
            ("VERIFY_EVIDENCE", "PRESERVE_DELIVERY", "retain"),
        )
        loop = text(".kilo/command/loop.md")
        self.assertIn("not invented ELIGIBLE_NOW, BLOCKED, WAIT or a fabricated missing contract", loop)
        self.assertIn("Identify the exact missing check and attempt authorized read-only evidence recovery", loop)
        self.assertIn("unknown evidence never proves a gate or readiness", loop)

    def test_exhaustive_queue_empty_distinguishes_gates_exclusions_and_unknowns(self) -> None:
        assessments = dependency_assessments()
        self.assertEqual(
            assessments["fresh_exhaustive_queue_without_verified_eligible"],
            ("NO_VERIFIED_ELIGIBLE", "QUEUE_EMPTY", "report_exclusions_verified_gates_unverified"),
        )
        self.assertEqual(sum(rule[1] == "QUEUE_EMPTY" for rule in assessments.values()), 1)
        loop = text(".kilo/command/loop.md")
        for invariant in (
            "Before WAIT, BLOCKED, STOP_AND_ASK or QUEUE_EMPTY",
            "refresh the FULL canonical open-issue queue, paging to exhaustion",
            "responsible owner, exact canonical evidence, required check/action and stage",
            "implementation, integration, acceptance or retirement",
            "with UNVERIFIED requirements still explicit",
            "not an exhaustively assessed QUEUE_EMPTY",
            "it must identify the exact external action or owner decision",
            "not whole Creatidy program inactivity",
            "Apply Dependency Evidence Before Inactivity before terminal reporting",
        ):
            with self.subTest(invariant=invariant):
                self.assertIn(invariant, loop)
        for path in (".kilo/rules/10-task-system.md", ".kilo/rules/35-technical-recovery.md"):
            with self.subTest(path=path):
                contract = text(path)
                self.assertIn("Before WAIT, BLOCKED, STOP_AND_ASK or QUEUE_EMPTY", contract)
                self.assertIn("UNVERIFIED", contract)
                self.assertIn("exact", contract)
                self.assertIn("read-only", contract)
                self.assertIn("acceptance/retirement stage", contract)

    def test_continuous_security_review_replaces_per_pr_daybreak_gates(self) -> None:
        for path in (
            "AGENTS.md", "docs/llm-operating-policy.md", "docs/security.md",
            ".kilo/command/loop.md", ".kilo/command/finish-pr.md", ".kilo/command/review-pr.md",
            ".kilo/agents/pr-reviewer.md", ".kilo/rules/10-task-system.md",
            ".kilo/rules/35-technical-recovery.md", ".kilo/rules/40-llm-operating-policy.md",
            ".kilo/rules/validation.md",
        ):
            with self.subTest(path=path):
                contract = text(path)
                self.assertIn("D-081", contract)
                self.assertIn("independent", contract.lower())
                self.assertIn("security", contract.lower())
                self.assertIn("release", contract.lower())
                self.assertIn("not a PR merge gate", contract)
                self.assertNotIn("pending manual-security gate and stop before merge", contract)
                self.assertNotIn("READY_FOR_OWNER_SECURITY_REVIEW is a terminal handoff", contract)
                self.assertNotIn("ordinary approval alone cannot close it", contract)
        agents = text("AGENTS.md")
        self.assertIn("Security Review — Continuous PR Security and Final Project Audit", agents)
        self.assertIn("P0/P1 defects, unresolved material security findings and data-integrity risks block merge", agents)
        policy = text("docs/llm-operating-policy.md")
        self.assertIn("sufficiently capable model", policy)
        self.assertIn("never deferred to the final audit", policy)
        loop = text(".kilo/command/loop.md")
        self.assertLess(loop.index("## FINISH"), loop.index("## Security Review"))
        self.assertLess(loop.index("## Security Review"), loop.index("## MERGE"))
        self.assertIn("ordinary correctness/security acceptance covers those same exact objects", loop)
        self.assertIn("Continue to MERGE without a routine owner confirmation", loop)

    def test_final_daybreak_audit_is_one_frozen_candidate_release_gate(self) -> None:
        policy = text("docs/llm-operating-policy.md")
        audit = policy.split("### Final Release-Candidate Audit", 1)[1].split("## Evidence work", 1)[0]
        for requirement in (
            "before the first production release", "one frozen release-candidate revision",
            "complete integrated product", "Authentication, credentials and authorization",
            "Provider routing and exact execution identity", "Gateway protocol boundaries and tool handling",
            "SQLite persistence, migrations and concurrency", "Worker and native-agent execution boundaries",
            "Secrets, logs and diagnostics", "Network exposure and TLS",
            "Recovery, failure handling and data integrity", "Significant security findings from prior PR reviews",
            "Relevant integration and deployment assumptions", "corrected and verified before release",
            "changed candidate cannot reuse stale audit approval", "not an automatic CI check",
            "No Daybreak execution, credentials, provisioning, release, deployment or promotion to main",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, audit)
        release = text("docs/release-engineering.md")
        self.assertIn("D-081", release)
        self.assertIn("before the first production release", release.lower())
        self.assertIn("not enforced by the existing release workflow", release)

    def test_daybreak_access_is_future_verified_not_deprecated_alias_or_router_support(self) -> None:
        policy = text("docs/llm-operating-policy.md")
        audit = policy.split("### Final Release-Candidate Audit", 1)[1].split("## Evidence work", 1)[0]
        for requirement in (
            "2026-10-25", "https://developers.openai.com/api/docs/guides/daybreak",
            "https://developers.openai.com/api/docs/models/gpt-daybreak-blue-latest.md",
            "deprecated", "`access_programs.cyber`", "organization approval", "project",
            "model-specific", "actual available model, program, access level and execution mechanism",
            "Codex subscription does not establish Daybreak API access",
            "selected program is not effective security-review acceptance",
            "bounded `/v1/responses` subset does not support `access_programs`",
            "do not hardcode a future reviewer alias", "RUNTIME_UNOBSERVABLE",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, audit)

    def test_security_timing_supersession_preserves_history_pause_and_product_scope(self) -> None:
        decisions = text("docs/decisions.md")
        decision = decisions.split("### D-081 - Continuous PR security and final project audit", 1)[1]
        for requirement in (
            "2026-10-25T18:46:24Z", "ses_e8b9d5991ffeHiYz2c7oRH9BA2", "#219",
            "D-053 point 9", "D-078", "Do not propagate", "retrospectively rewrite historical", "#6", "UNCONSUMED",
            "#209", "owner-paused", "SQLite transition race", "not deferred", "17-18",
            "No product, catalog, model-selection, provider-routing or review-infrastructure change",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, decision)
        self.assertIn("D-081 supersedes prospective per-PR Daybreak requirements", decisions.split("### D-001", 1)[0])

    def test_pre_delivery_gates_refresh_queue_without_terminating_or_resetting_history(self) -> None:
        transitions = eligibility_transitions()
        gates = ("unmet_prerequisite", "missing_producer", "missing_contract_artifact", "known_dependency_gate")
        for gate in gates:
            with self.subTest(gate=gate):
                before, after, action = transitions[gate]
                self.assertEqual((before, after, action), ("SELECT", "PRESERVE_DELIVERY", "retain"))
                fresh_queue = (175, 182)
                gated_this_cycle = {175}
                eligible = tuple(issue for issue in fresh_queue if issue not in gated_this_cycle)
                self.assertEqual(eligible, (182,))
                self.assertNotIn(before, ("BLOCKED", "STOP_REVISE", "STOP_AND_ASK"))
                gated_this_cycle.add(182)
                eligible = tuple(issue for issue in fresh_queue if issue not in gated_this_cycle)
                outcome = eligible[0] if eligible else transitions["all_ineligible_queue"][0]
                self.assertEqual(outcome, "QUEUE_EMPTY")
        section = text(".kilo/command/loop.md").split(
            "## Post-Selection Eligibility Revalidation", 1
        )[1].split("## IMPLEMENT", 1)[0]
        for invariant in (
            "BEFORE the first substantive implementation mutation",
            "no implementation commit, no current authorized implementation PR",
            "including documentation/contract work",
            "Prior delivery in another checkout/session still counts",
            "Make no speculative implementation, invented producer semantics or workaround",
            "Keep the issue open and unchanged",
            "clean current develop", "rebuild the FULL canonical issue queue, paging to exhaustion",
            "not a permanent exclusion or authority from progress memory",
            "revalidate gates against current canonical/upstream evidence each cycle",
            "If all remaining issues are ineligible, QUEUE_EMPTY",
            "a gated candidate alone never emits BLOCKED",
        ):
            self.assertIn(invariant, section)

    def test_started_delivery_and_real_stops_cannot_be_evaded_by_a_gate(self) -> None:
        transitions = eligibility_transitions()
        for has_commit, has_pr, has_changes in ((True, False, False), (False, True, False), (False, False, True)):
            with self.subTest(commit=has_commit, pr=has_pr, changes=has_changes):
                phase = 1 if has_commit or has_pr or has_changes else 0
                self.assertEqual(transitions["missing_producer"][phase], "PRESERVE_DELIVERY")
        for condition, expected in (
            ("genuine_owner_decision", "STOP_AND_ASK"),
            ("eligible_execution_problem", "RECOVER"),
            ("exhausted_machinery_failure", "BLOCKED"),
        ):
            self.assertEqual(transitions[condition], (expected, expected, "retain"))
        self.assertEqual(transitions["review_findings_at_bound"], ("NOT_APPLICABLE", "STOP_REVISE", "retain"))
        self.assertTrue(all(rule[2] == "retain" for rule in transitions.values()))
        for path in (".kilo/rules/10-task-system.md", ".kilo/rules/35-technical-recovery.md"):
            self.assertIn("post-selection eligibility revalidation", text(path))

    def test_repository_policy_override_preserves_product_and_validation(self) -> None:
        agents = text("AGENTS.md")
        self.assertIn("D-069 supersedes D-015/D-029's development-delivery", agents)
        self.assertIn("General non-delivery work retains", agents)
        self.assertIn("generic agent workflow frameworks", agents)
        policy = text("docs/llm-operating-policy.md")
        self.assertIn("D-084 removes the former static selector profiles and ratings", policy)
        self.assertIn("Security-critical work retains rigorous ordinary independent security assessment", policy)
        validation = text(".kilo/rules/validation.md")
        for command in ("uv sync --only-dev", "make check", "uv run basedpyright", "git diff --check"):
            self.assertIn(command, validation)
        for evidence in (
            "exact committed source or explicitly identified merge tree",
            "not a routine duplicate before every commit",
            "cannot turn a missing CI result or platform-specific check into a claimed CI/platform PASS",
            "complete, disjoint case identities including parameterized cases",
        ):
            self.assertIn(evidence, validation)
        self.assertIn("explicit `/loop`", text(".kilo/rules/20-forgejo-mcp.md"))
        self.assertIn("STOP_AND_ASK stops the whole invocation", text(".kilo/rules/30-implementation-discipline.md"))

    def test_practical_review_scope_ci_and_optional_checks(self) -> None:
        reviewer = text(".kilo/agents/pr-reviewer.md")
        for requirement in (
            "every changed hunk",
            "issue requirements, accepted decisions, producer contracts and test adequacy",
            "Scope provenance/license verification to material claims and reuse affected by this PR",
            "do not audit unrelated dependencies",
            "complete producer environment",
            "Independently verify authoritative CI status for the exact reviewed HEAD",
            "including applicable required checks",
            "missing, stale, pending, failed or ambiguous status",
            "unavailable job detail alone does not invalidate the status or require COMMENT",
            "Do not claim unobserved steps or waive mandatory validation",
            "Reviewer full-suite reruns are not required",
            "Targeted local investigations are optional",
            "An unavailable optional check does not automatically require COMMENT",
            "unresolved material uncertainty still prevents APPROVE",
            "Implementation validation remains mandatory",
            "Mandatory security/producer/release gates remain binding",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, reviewer)

    def test_review_verdict_suggestions_and_session_budget_are_consistent(self) -> None:
        reviewer = text(".kilo/agents/pr-reviewer.md")
        finish = text(".kilo/command/finish-pr.md")
        review = text(".kilo/command/review-pr.md")
        loop = text(".kilo/command/loop.md")
        recovery = text(".kilo/rules/35-technical-recovery.md")
        policy = text("docs/llm-operating-policy.md")
        for document in (reviewer, finish, review, loop, recovery, policy):
            with self.subTest(document=document[:80]):
                self.assertIn("suggestions", document)
                self.assertIn("NO_RESULT", document)
                self.assertIn("review", document.lower())
        self.assertIn("Block for consequences, not labels", reviewer)
        self.assertIn("a P2 label alone does not", reviewer)
        self.assertIn("Use `findings` only for blockers", reviewer)
        self.assertIn("60 minutes or 60 read-only", reviewer)
        self.assertIn("one deadline wakeup", finish)
        self.assertIn("stop a still-busy reviewer", finish)
        self.assertIn("do not chain short", finish.lower())
        self.assertIn("The author verifies findings against code and acceptance", policy)
        self.assertIn("do not re-fetch identical sources", policy)
        self.assertIn("NO_RESULT", text("docs/decisions.md"))

    def test_final_command_inventory(self) -> None:
        self.assertEqual(
            sorted(path.name for path in (ROOT / ".kilo/command").iterdir()),
            ["finish-pr.md", "implement-issue.md", "loop.md", "review-pr.md"],
        )

    def test_architecture_assessment_is_required_before_non_approval_response(self) -> None:
        finish = text(".kilo/command/finish-pr.md")
        for requirement in (
            "Exact current `APPROVE` bypasses this gate",
            "Missing, malformed, unverified or stale review results stay on the existing technical/currentness path",
            "For valid current `REQUEST_CHANGES` or `COMMENT`, assess before choosing a response",
            "including on reentry, apply the Architecture Assessment gate below. Only then understand/reproduce",
            "no current non-APPROVE assessment is outstanding",
            "native Agent Manager session in the same designated checkout with the primary `review-architect` profile",
            "No owner relay, Task/subagent, model launcher or substitute role",
            "Assessment does not consume a whole-PR review ordinal",
            "Do not self-assess or spend a new reviewer slot to work around it",
            "No assessment replaces exact independent APPROVE",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, finish)
        self.assertIn("Apply `/finish-pr`'s Architecture Assessment gate", text(".kilo/command/loop.md"))
        self.assertNotIn("review-architect", text(".kilo/command/review-pr.md"))

    def test_architecture_assessment_rejects_stale_and_incomplete_results(self) -> None:
        assessment = text(".kilo/command/finish-pr.md").split("## Architecture Assessment", 1)[1]
        for requirement in (
            "After return and before reusing a recorded assessment, read the actual local branch and HEAD",
            "clean checkout on the selected PR branch at the frozen HEAD",
            "require the same open/unmerged PR targeting develop with the same source branch and exact HEAD/base",
            "recompute the merge-base",
            "On mismatch, discard the assessment for decision-making",
            "Verify native session identity, role, provenance and terminal JSON",
            "echoed ordinal, SHAs and verdict to the exact original review",
            "coverage of every original finding and every material concern in COMMENT limitations",
            "Empty assessments are valid only when there are no concerns to assess",
            "Technically prevented or incomplete coverage is unusable",
            "canonical Issue/PR history beside the original review and ordinal",
            "apply bounded recovery on the same review",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, assessment)

    def test_architecture_advice_preserves_evidence_and_existing_authority(self) -> None:
        architect = text(".kilo/agents/review-architect.md")
        finish = text(".kilo/command/finish-pr.md")
        for disposition, role_guard, finish_guard in (
            ("IN_SCOPE_FIX", "within existing authority and accepted behavior", "capacity for fresh review"),
            ("NO_MATERIAL_FINDING", "whether it fits the reviewer mandate", "cannot justify a patch"),
            ("NEEDS_EVIDENCE", "name the unresolved gap and a concrete authorized next check", "before acting on disputed or unproved concerns"),
            ("OWNER_DECISION_NEEDED", "materially distinct options and consequences", "follow the class-B decision"),
        ):
            with self.subTest(disposition=disposition):
                self.assertIn(disposition, architect)
                self.assertIn(role_guard, architect.lower())
                self.assertIn(finish_guard, finish)
        self.assertIn("historical or hypothetical case is in scope", architect)
        self.assertIn("Distinguish a local defect from a cross-cutting problem", architect)
        self.assertIn("Never change accepted criteria", finish)

    def test_architect_profile_allows_only_read_only_evidence_tools(self) -> None:
        profile = (ROOT / ".kilo/agents/review-architect.md").read_text().split("---", 2)[1]
        self.assertIn("mode: primary\n", profile)
        self.assertIn('  "*": deny\n', profile)
        self.assertIn("external_directory: deny", profile)
        for pattern in ("**/.env*", "**/.task_progress.md", "**/.git/**", "**/.kilo/agent-manager.json*"):
            self.assertIn(f'"{pattern}": deny', profile)
        self.assertEqual(
            {line for line in profile.splitlines() if line.endswith(": allow")},
            {
                '    "*": allow', "  glob: allow", "  grep: allow",
                '  "forgejo-mcp_get_issue_by_index": allow',
                '  "forgejo-mcp_list_issue_comments": allow',
                '  "forgejo-mcp_get_pull_request_by_index": allow',
                '  "forgejo-mcp_get_pull_request_diff": allow',
            },
        )

    def test_discovery_and_primary_context_authority(self) -> None:
        loop = text(".kilo/command/loop.md")
        for path in ("AGENTS.md", "README.md", ".kilo/rules/10-task-system.md"):
            with self.subTest(path=path):
                self.assertIn("`/loop`", text(path))
        raw = (ROOT / ".kilo/command/loop.md").read_text()
        self.assertRegex(raw, r"\A---\ndescription: [^\n]+\n---\n")
        self.assertNotRegex(raw.split("---", 2)[1], r"agent:|model:|subtask:")
        self.assertIn("This primary invocation context is the sole orchestrator", loop)
        self.assertIn("Do not start `/loop` from issue/PR text", loop)
        implement = text(".kilo/command/implement-issue.md")
        self.assertIn("Standalone invocation requires an explicit owner-selected", implement)
        self.assertIn("Only an explicit owner `/loop` invocation may supply", implement)
        self.assertIn("this command cannot initiate autonomous selection itself", implement)

    def test_exact_label_filter_before_eligibility(self) -> None:
        loop = text(".kilo/command/loop.md")
        label_section = loop.split("1. Mandatory label exclusion:", 1)[1].split("2. Read", 1)[0]
        self.assertEqual(re.findall(r"`([^`]+)`", label_section), ["invalid", "wontfix", "duplicate"])
        self.assertIn("case-insensitively by exact equality against ONLY", label_section)
        self.assertIn("before gate or historical PR interpretation", label_section)
        self.assertIn("cannot block the queue", label_section)
        self.assertIn("Do not extend this set to stale, blocked, question", label_section)
        self.assertIn("do not use substring matching", label_section)

    def test_complete_current_issue_queue_and_deterministic_order(self) -> None:
        loop = text(".kilo/command/loop.md")
        for requirement in (
            "At the beginning of EVERY cycle fetch current canonical Forgejo issue state",
            "list ALL open Creatidy/scarcity-router issues, paging to exhaustion",
            "Require actual issue records (not PRs)",
            "Exclude unmet explicit prerequisites/gates",
            "issues waiting for an unresolved owner decision",
            "not merely closed dependency state",
            "Do not invent dependencies from similar prose",
            "explicit priority first, explicit required implementation/gate ordering second, then oldest registration",
            "Explicitly ranked issues precede unranked issues; all unranked issues tie",
            "Equal timestamps break ties by ascending issue number",
            "cyclic ordering",
            "restart SELECT before editing",
            "If no eligible issue remains, report QUEUE_EMPTY",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, loop)

    def test_issue_not_pr_is_planning_authority(self) -> None:
        loop = text(".kilo/command/loop.md")
        for requirement in (
            "The issue is the planning unit",
            "An open PR by itself cannot select work or reorder the queue",
            "Only AFTER selection inspect linked PRs",
            "Historical, superseded or abandoned PRs do not authorize restarting an experiment",
            "Historical STOP_REVISE is not restart authority",
            "Multiple apparently current PRs with no settled disposition require STOP_AND_ASK",
            "merged status alone does not prove acceptance",
        ):
            self.assertIn(requirement, loop)



    def test_d069a_exception_contract_is_integrated_finite_and_issue_specific(self) -> None:
        raw = (ROOT / "docs/decisions.md").read_text()
        section = raw.split("### D-069A - Canonical owner-authorized finite review exceptions", 1)[1].split(
            "### D-070", 1
        )[0]
        normalized = " ".join(section.split())
        for requirement in (
            "has no operational effect until the change is integrated into `develop`",
            "does not authorize an exception for #212",
            "D-069's ten-review maximum remains the default",
            "positive finite integer maximum and exact task scope",
            "original source bytes and digest",
            "Kilo-authored transcription is not owner-authored",
            "the local excluded ledger records usage only",
            "do not reserve or dispatch #10 or #11",
            "issue #210 comment #17258",
            "intended maximum 11",
            "Maximum 20 only for #212/PR #213 under that direct amendment",
            "an exception cannot transfer to another issue/pr",
            "assign reviewer roles from the currently unmet approval gates",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement.lower(), normalized.lower())

        exception_rows: dict[str, str] = {}
        for line in section.splitlines():
            stripped = line.strip()
            if not stripped.startswith("|") or stripped.startswith("| ---") or stripped.startswith("| Case |"):
                continue
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            self.assertEqual(3, len(cells), msg=line)
            exception_rows[cells[0]] = cells[2]
        expected_outcomes = {
            "Normal delivery": "Default maximum 10.",
            "Bootstrap #212": "Maximum 20 only for #212/PR #213 under that direct amendment",
            "Pending #210 allocation": "do not reserve/dispatch #10 or #11",
            "Ledger-only extension": "Deny exception; keep default 10.",
            "Scope mismatch": "Deny transfer",
            "Stale or ambiguous evidence": "Fail closed at default 10",
            "Verified finite exception": "Use only that finite maximum for that issue/PR",
            "Gate requires another reviewer role": "stop at the effective bound",
        }
        self.assertEqual(set(expected_outcomes), set(exception_rows))
        for case, outcome in expected_outcomes.items():
            with self.subTest(exception_case=case):
                self.assertIn(outcome.lower(), exception_rows[case].lower())
        self.assertNotIn(".review-evidence-210/pr-reviewer-input", section)
        self.assertIn(
            "The #185/PR #209 and #205/PR #206 histories and any separately recorded owner scopes remain exclusive",
            normalized,
        )
        self.assertIn("none transfers authority to #210 or #212", normalized)
        d070 = raw.split("### D-070 - Autonomous technical recovery before owner escalation", 1)[1]
        self.assertIn(
            "The default ten-review ceiling is subject to D-069A's exact finite canonical owner exceptions and the separately recorded one-time direct owner supersession for issue #212/PR #213",
            " ".join(d070.split()),
        )
        for path in (
            "AGENTS.md",
            ".kilo/rules/10-task-system.md",
            ".kilo/rules/35-technical-recovery.md",
            ".kilo/command/finish-pr.md",
            ".kilo/command/review-pr.md",
            ".kilo/command/loop.md",
            "docs/llm-operating-policy.md",
        ):
            policy = " ".join(text(path).split())
            with self.subTest(policy_path=path):
                self.assertIn("D-069A", policy)
                self.assertIn("default", policy.lower())
                self.assertIn("integrated", policy.lower())


    def test_exact_approval_and_loop_only_pr_merge(self) -> None:
        finish = text(".kilo/command/finish-pr.md")
        self.assertIn("only an explicit applicable `/loop` can later merge/close", finish)
        self.assertIn("Any HEAD/base change invalidates approval", finish)
        self.assertIn("Exit0, labels, self-report or tests alone are not approval", finish)
        self.assertIn("complete actual changes", finish)
        loop = text(".kilo/command/loop.md")
        merge = loop.split("## MERGE", 1)[1].split("## COMPLETE", 1)[0]
        for requirement in (
            "Only this explicit `/loop` authority permits merging",
            "re-fetch canonical PR metadata and current canonical develop",
            "approved HEAD/base exactly match current remote and local frozen objects",
            "empty blocking findings, clean checkout, successful required full-gate evidence for the actual CI checkout/explicit merge tree, open/unmerged PR and target develop",
            "Verify all required CI steps and HEAD/base currentness; a badge alone is insufficient",
            "return to FINISH with the SAME counter",
            "Recheck selected issue authority/acceptance/gates/labels",
            "`forgejo-mcp_merge_pull_request`",
            "style `merge`",
            "no force_merge, no auto-merge or branch deletion",
            "Unavailable supported merge operation is BLOCKED",
            "never invent direct Git/REST integration or push to develop",
        ):
            self.assertIn(requirement, merge)

    def test_pre_merge_label_exclusion_returns_to_selection_without_termination(self) -> None:
        loop = text(".kilo/command/loop.md")
        select_filter = loop.split("1. Mandatory label exclusion:", 1)[1].split("2. Read", 1)[0]
        merge = loop.split("## MERGE", 1)[1].split("## COMPLETE", 1)[0]
        exclusion = merge.split("Pre-merge exclusion:", 1)[1].split("For nonexcluded issues,", 1)[0]
        self.assertEqual(re.findall(r"`([^`]+)`", exclusion), re.findall(r"`([^`]+)`", select_filter))
        for requirement in (
            "fresh canonical MCP issue record",
            "same case-insensitive exact-match filter as SELECT step 1 against ONLY",
            "before other revalidation",
            "do not merge the PR or close the issue as completed",
            "Record that the current delivery became excluded by canonical issue disposition",
            "Leave branch/PR history intact unless separately authorized",
            "return the SAME checkout to clean current develop",
            "checkout-return rules only, not its completion/closure steps",
            "Return to SELECT and rebuild the queue from fresh canonical Forgejo state",
            "This exclusion transition is nonterminal",
            "do not emit STOP_AND_ASK, STOP_REVISE or BLOCKED for the exclusion",
            "Do not broaden this path to stale, blocked, question or other labels",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, exclusion)
        self.assertLess(merge.index("Pre-merge exclusion:"), merge.index("verify approved HEAD/base"))

    def test_completion_follows_verified_merge_and_acceptance(self) -> None:
        complete = text(".kilo/command/loop.md").split("## COMPLETE", 1)[1].split("## Terminal Reporting", 1)[0]
        for requirement in (
            "Verify PR actually merged",
            "recorded merge commit is present in develop",
            "approved HEAD is its ancestor",
            "Verify the linked issue's acceptance against integrated evidence",
            "Only after verified merge AND acceptance",
            "`forgejo-mcp_issue_state_change`",
            "verify actual closed state",
            "Already-merged stale-open issues require the same ancestry/acceptance evidence",
            "Closure/reporting failure is BLOCKED",
            "return this SAME checkout to current develop",
            "only fast-forward a nondivergent local develop",
            "Then SELECT again with a fresh canonical queue",
        ):
            self.assertIn(requirement, complete)

    def test_stop_boundary_and_repository_safety(self) -> None:
        loop = text(".kilo/command/loop.md")
        self.assertIn("Ordinary reviewer sessions and result collection are autonomous", loop)
        self.assertIn("genuine unsupported native session/result capability", loop)
        self.assertNotIn("explicit visible-review handoff with its exact pending gate", loop)
        self.assertIn("Daybreak availability cannot terminate ordinary PR delivery", loop)
        self.assertIn("#212/PR #213 is complete", loop)
        self.assertIn("all #1-20 are consumed", loop)
        self.assertIn("No #20 reuse, #21 or transfer", loop)
        self.assertIn("STOP_AND_ASK stops the ENTIRE invocation immediately", loop)
        self.assertIn("never skip the selected issue and continue another", loop)
        for boundary in (
            "architecture/ product direction",
            "material public-contract changes",
            "business/product GO/STOP",
            "security/privacy expansion",
            "licensing/redistribution acceptance",
            "meaningful new financial cost",
            "external credentials/access",
            "destructive/irreversible operations",
            "incompatible acceptance",
            "material scope expansion",
            "explicitly owner-reserved decisions",
        ):
            self.assertIn(boundary, loop)
        for requirement in (
            "exactly one designated delivery checkout",
            "Only one context may mutate it at a time",
            "No stash/reset of unrelated owner work",
            "second controller",
            "Do not use Scarcity Router for model selection, execution, orchestration, telemetry or operation",
            "No mutation outside Creatidy/scarcity-router",
            "Model Intelligence, Kernel, Console, creatidy-onprem and other repositories are out of scope",
            "Never touch main, release or deploy",
            "Never push directly to develop",
            "Do not create speculative issues",
        ):
            self.assertIn(requirement, loop)

    def test_recovery_contract_is_shared_across_commands_and_rules(self) -> None:
        for path in (
            "AGENTS.md", "README.md", "docs/llm-operating-policy.md",
            ".kilo/command/loop.md", ".kilo/command/implement-issue.md",
            ".kilo/command/review-pr.md", ".kilo/command/finish-pr.md",
            ".kilo/agents/pr-reviewer.md", ".kilo/rules/10-task-system.md",
            ".kilo/rules/20-forgejo-mcp.md",
            ".kilo/rules/30-implementation-discipline.md", ".kilo/rules/40-local-search.md",
            ".kilo/rules/40-llm-operating-policy.md", ".kilo/rules/validation.md",
        ):
            with self.subTest(path=path):
                self.assertIn("35-technical-recovery.md", text(path))
        for path in (".kilo/command/finish-pr.md", "docs/llm-operating-policy.md"):
            self.assertNotIn("one diagnosed corrected retry", text(path).lower())
        recovery = text(".kilo/rules/35-technical-recovery.md")
        for requirement in (
            "A: Engineering / execution blocker", "B: Genuine owner decision",
            "three materially different recovery attempts per obstacle",
            "120 minutes of technical recovery per issue delivery",
            "Keep minimal attempts/time across reentry, phases and sessions canonically",
            "including failed/COMMENT attempts and failover",
            "never repeat a failed operation with the same relevant inputs and environment",
            "Session/model change alone is not a diagnosis",
            "minimum sufficient authorized technical remediation automatically",
            "Owner attention is scarce",
            "No persistent service, privileged container, Docker socket mount or security weakening",
            "No blind retries", "The default effective ceiling is 10",
            "Never dispatch beyond the effective ceiling",
        ):
            self.assertIn(requirement, recovery)

    def test_secret_safe_and_independent_public_evidence_recovery(self) -> None:
        recovery = text(".kilo/rules/35-technical-recovery.md")
        for requirement in (
            "Environment-inheritance tests inherit synthetic test values, never real credentials",
            "synthetic HOME, cache and temp directories",
            "locked/approved development dependencies",
            "Mount the repository read-only",
            "only required paths", "do not copy secrets into images or print environment values",
            "Diagnostics retain names/categories, not values",
            "try an alternative available read path, then fetch/clone the exact public revision",
            "preserve pin, origin and provenance",
            "implementer research conclusions are not independent verification",
            "Connector failure is not an implementation finding",
            "model-bound gates, read-only permissions and reviewer independence",
            "Do not bypass tool restrictions or silently substitute a required restricted reviewer",
        ):
            self.assertIn(requirement, recovery)

    def test_terminal_recovery_contracts_do_not_fabricate_decisions(self) -> None:
        recovery = text(".kilo/rules/35-technical-recovery.md")
        for requirement in (
            "review finding", "infrastructure failure", "reviewer disagreement / uncertainty",
            "The exact unresolved decision",
            "Why it is owner-controlled rather than an engineering problem",
            "Reasonable autonomous remediation paths considered",
            "Why they cannot resolve it without changing authority, architecture, security, scope, cost",
            "The smallest set of materially distinct choices",
            "BLOCKED requires exhausted authorized technical paths/budget",
            "Class-B decisions instead require STOP_AND_ASK / OWNER_DECISION_NEEDED with all five decision fields",
            "Do not ask an artificial question for an external non-decision blocker",
            "If native Kilo session/result capability is genuinely unavailable after bounded",
            "Preserve mandatory full validation",
        ):
            self.assertIn(requirement, recovery)
        blocked_contract = recovery.split("BLOCKED requires", 1)[1].split("State the exact", 1)[0]
        self.assertNotIn("or a genuine owner decision", blocked_contract)

    def test_visible_harnesses_replace_launchers_and_local_receipt_gates(self) -> None:
        for path in ("AGENTS.md", ".kilo/command/finish-pr.md", ".kilo/command/review-pr.md",
                     ".kilo/command/implement-issue.md", ".kilo/command/loop.md",
                     ".kilo/rules/35-technical-recovery.md", ".kilo/rules/validation.md",
                     "docs/llm-operating-policy.md"):
            content = text(path)
            with self.subTest(path=path):
                self.assertIn("visible", content.lower())
                self.assertNotRegex(content, r"\.review-evidence-\d+/")
                self.assertNotIn("run-owner-review.sh", content)
                self.assertNotIn("standalone_run_argv", content)
        finish = text(".kilo/command/finish-pr.md")
        self.assertIn("native Agent Manager", finish)
        self.assertIn("do not require the owner to start the session", finish.lower())
        self.assertIn("do not ask the owner to copy or relay prompts/results", finish.lower())
        self.assertIn("No persistent `.review-evidence-*`", finish)
        self.assertIn("not original owner authority", finish)
        self.assertIn("#212/PR #213 is complete", text(".kilo/rules/validation.md"))

    def test_independent_review_is_conversational_and_native(self) -> None:
        agents = text("AGENTS.md")
        contract = agents.split("## Independent Review — Conversational Separation", 1)[1]
        contract = contract.split("## Bounded review lifecycle", 1)[0]
        for requirement in (
            "fresh, separate reviewer conversation",
            "separation of conversational state and judgment",
            "The reviewer MAY use the same repository",
            "A separate worktree, checkout, container, sandbox",
            "NOT required solely for reviewer independence",
            "Do not transfer the implementation conversation",
            "The reviewer remains read-only and reviews the exact intended source revision",
            "MUST be handled autonomously through supported native Kilo session functionality",
            "never require owner prompt or response relay",
            "MUST NOT be interpreted as a requirement to create a managed worktree",
            "The native Kilo session start is permitted and user-visible",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)

        loop = text(".kilo/command/loop.md")
        finish = text(".kilo/command/finish-pr.md")
        review = text(".kilo/command/review-pr.md").lower()
        reviewer = text(".kilo/agents/pr-reviewer.md")
        llm_policy = text(".kilo/rules/40-llm-operating-policy.md").lower()
        recovery = text(".kilo/rules/35-technical-recovery.md").lower()
        self.assertIn("native Kilo Agent Manager", loop)
        self.assertIn("kilo_local_recall", loop)
        self.assertIn("native Agent Manager", finish)
        self.assertIn("orchestrator verifies canonical repo/pr/linked issue", review)
        self.assertIn("inspect the complete diff and intended source", review)
        self.assertIn("read-only git/forgejo getters", review)
        self.assertIn("no separate worktree is required", review)
        self.assertIn("the owner need not start or relay them", llm_policy)
        self.assertNotIn("reviewer starts remain an explicit visible user action", llm_policy)
        self.assertIn("Verify canonical refs, the complete compact diff, and actual", reviewer)
        self.assertIn('"*": deny', reviewer)
        self.assertIn('"*": allow', reviewer)
        self.assertIn('"**/.env*": deny', reviewer)
        self.assertIn('"**/.task_progress.md": deny', reviewer)
        self.assertIn('"**/.git/**": deny', reviewer)
        self.assertIn('"**/.kilo/agent-manager.json.*.tmp": deny', reviewer)
        self.assertIn('"**/.config/kilo/**": deny', reviewer)
        self.assertIn('"**/.local/share/kilo/**": deny', reviewer)
        self.assertIn('"**/.kilocode/**": deny', reviewer)
        self.assertIn('"**/tmp/kilo/**": deny', reviewer)
        self.assertIn("external_directory: deny", reviewer)
        self.assertIn("glob: allow", reviewer)
        self.assertIn("grep: allow", reviewer)
        self.assertIn("list: allow", reviewer)
        self.assertIn("semantic_search: allow", reviewer)
        self.assertIn('"forgejo-mcp_get_*": allow', reviewer)
        self.assertIn('"forgejo-mcp_list_*": allow', reviewer)
        self.assertIn('"forgejo-mcp_search_*": allow', reviewer)
        for tool in ("edit", "write", "apply_patch", "task"):
            with self.subTest(tool=tool):
                self.assertIn(f"{tool}: deny", reviewer)
        for rule in (
            '"*": deny', '"*--output*": deny', '"*--ext-diff*": deny',
            '"*--textconv*": deny', '"*>*": deny', '"*;*": deny',
            '"*|*": deny', '"*&*": deny',
        ):
            self.assertIn(rule, reviewer)
        self.assertIn('"git ls-remote https://forgejo.creatidy.com/Creatidy/scarcity-router refs/heads/develop refs/heads/*": allow', reviewer)
        self.assertIn('"git ls-remote * -*": deny', reviewer)
        self.assertNotIn('"forgejo-mcp_create_', reviewer)
        self.assertNotIn('"forgejo-mcp_update_', reviewer)
        self.assertNotIn('"forgejo-mcp_delete_', reviewer)
        self.assertNotIn(
            "a required user-visible review start is an explicit pending-gate handoff",
            recovery,
        )
        self.assertIn(
            "only a genuinely unsupported native kilo session/result capability after bounded recovery",
            recovery,
        )

        for path in (
            "AGENTS.md", ".kilo/command/loop.md", ".kilo/command/review-pr.md",
            ".kilo/command/finish-pr.md", ".kilo/command/implement-issue.md",
            ".kilo/rules/10-task-system.md", ".kilo/rules/35-technical-recovery.md",
            ".kilo/rules/40-llm-operating-policy.md", ".kilo/rules/validation.md",
            "docs/llm-operating-policy.md",
        ):
            content = text(path).lower()
            with self.subTest(path=path):
                self.assertNotIn("the user explicitly opens a fresh", content)
                self.assertNotIn("the user selects/starts the model", content)
                self.assertNotIn("user explicitly selects the model and starts", content)

    def test_development_validator_has_no_harness_or_inference_execution_path(self) -> None:
        source = (ROOT / "tools/reviewer_packet.py").read_text()
        tree = ast.parse(source)
        names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        git_helper = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_run")
        for removed in ("standalone_run_argv", "capture_session_id", "_debug_agent",
                        "verify_effective_standalone_permissions", "_export_standalone_session",
                        "_runtime_from_report", "standalone_environment"):
            self.assertNotIn(removed, names)
        self.assertIn('argv[0] != "git"', source)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if not isinstance(node.func.value, ast.Name) or node.func.value.id != "subprocess":
                continue
            self.assertEqual(node.func.attr, "run")
            command = node.args[0]
            if isinstance(command, ast.Name):
                self.assertEqual(command.id, "argv")  # Guarded Git-only helper above.
                assert node.end_lineno is not None and git_helper.end_lineno is not None
                self.assertGreater(node.lineno, git_helper.lineno)
                self.assertLessEqual(node.end_lineno, git_helper.end_lineno)
            else:
                assert isinstance(command, ast.List)
                self.assertEqual(ast.literal_eval(command.elts[0]), "git")
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertTrue({item.name.split(".")[0] for item in node.names}.isdisjoint(
                    {"openai", "httpx", "requests", "aiohttp", "litellm"}))

    def test_build_and_workflow_scripts_do_not_launch_development_models(self) -> None:
        paths = [ROOT / "Makefile", *sorted((ROOT / "tools").glob("*.py"))]
        for directory in (".github/workflows", ".forgejo/workflows", ".githooks", ".kilo/scripts"):
            if (ROOT / directory).is_dir():
                paths.extend(path for path in (ROOT / directory).rglob("*") if path.is_file())
        for path in paths:
            content = path.read_text()
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotRegex(content, r"\bkilo\s+(?:--pure\s+)?run\b")
                self.assertNotRegex(content, r"\bcodex\s+(?:exec|app-server|review)\b")
                self.assertNotRegex(content, r"\.review-evidence-\d+/")
        # Product adapters intentionally remain outside this development-script scope.
        self.assertTrue((ROOT / "scarcity_router").is_dir())

    def test_visible_profile_uses_read_only_native_tool_allowlist(self) -> None:
        profile = text(".kilo/agents/pr-reviewer.md")
        frontmatter = profile.split("---", 2)[1]
        for requirement in (
            "mode: all", '"*": deny', '"*": allow', '"**/.env*": deny',
            '"**/.task_progress.md": deny', '"**/.git/**": deny',
            '"**/.kilo/agent-manager.json.*.tmp": deny', "external_directory: deny",
        ):
            self.assertIn(requirement, frontmatter)
        self.assertNotRegex(frontmatter, r"\b(?:bash|edit|task):\s*allow")
        for requirement in (
            "NEW fresh user-visible",
            "Use only the read-only tools permitted above",
            "owner-approved source boundary",
            "do not access other repositories, credentials, external directories",
            "local Agent Manager state",
            "config/cache/",
            "tool-output state",
            "No desired verdict", "UX",
        ):
            self.assertIn(requirement.lower(), profile.lower())

    def test_reviewer_git_reads_exclude_filesystem_and_sensitive_paths(self) -> None:
        # Offline last-match wildcard checks, not proof of live Kilo enforcement.
        profile = (ROOT / ".kilo/agents/pr-reviewer.md").read_text()
        bash = profile.split("  bash:\n", 1)[1].split("---", 1)[0]
        rules = [
            (cast(str, json.loads(match[1])), match[2])
            for match in re.finditer(r'^    (".*"): (allow|deny)$', bash, re.M)
        ]
        self.assertNotIn(("git diff *", "allow"), rules)
        base, head = "1" * 40, "2" * 40
        for command, expected in (
            (f"git diff --merge-base {base} {head}", "allow"),
            (f"git diff --merge-base {base} {head} -- AGENTS.md", "allow"),
            (f"git diff --merge-base {base} {head} --stat", "allow"),
            (f"git show {head}:.kilo/agents/pr-reviewer.md", "allow"),
            ("git diff --check", "allow"),
            ("git diff --no-index -- AGENTS.md AGENTS.md", "deny"),
            ("git diff -- AGENTS.md /synthetic/outside-source", "deny"),
            ("git diff --no-index -- .env AGENTS.md", "deny"),
            ("git diff --no-index -- .task_progress.md AGENTS.md", "deny"),
            ("git diff --no-index -- .kilo/agent-manager.json AGENTS.md", "deny"),
            (f"git diff --merge-base {base} {head} --no-index AGENTS.md AGENTS.md", "deny"),
            (f"git diff --merge-base {base} {head} -- .env", "deny"),
            (f"git show {head}:.env", "deny"),
            (f"git show {head}:nested/.env.local", "deny"),
            (f"git show {head}:.task_progress.md", "deny"),
            (f"git show {head}:.kilo/agent-manager.json", "deny"),
            (f"git show {head}:.kilo/agent-manager.json.synthetic.tmp", "deny"),
            (f"git show {head}:.git/config", "deny"),
            (f"git diff --merge-base {base} {head} --output=/synthetic/output", "deny"),
        ):
            with self.subTest(command=command):
                decision = next(
                    (action for pattern, action in reversed(rules) if fnmatchcase(command, pattern)),
                    "deny",
                )
                self.assertEqual(decision, expected)

    def test_canonical_history_is_attributed_and_final_combined_slot_is_unchanged(self) -> None:
        decisions = text("docs/decisions.md")
        section = decisions.split("### D-077 - Transparent visible review", 1)[1].split("### U-014", 1)[0]
        for requirement in ("2026-10-20T18:58:08Z", "#18011", "agent transcriptions",
                            "historical hashes", "No historical failure/COMMENT is upgraded",
                            "#19's REQUEST_CHANGES with valid runtime audit", "#20 is reserved",
                            "unconsumed until actual invocation", "NEW final HEAD",
                            "BOTH implementation and security", "No script", "default ten elsewhere",
                            "no ordinary Kilo review", "no #21", "not a claim that deleted original owner files were Git-tracked"):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement.lower(), section.lower())
        self.assertIn("No local directory/history reconstruction", section)

# DeepCite UI Upgrade Checklist

This checklist is ordered from the smallest foundational improvements to the most obvious product-facing upgrades.

## 1. Visual Foundation

- [x] Establish a calmer background treatment with layered neutrals instead of a flat page fill.
- [x] Tighten the typography system around one primary sans family with clearer heading/body hierarchy.
- [x] Standardize panel styling across the app with shared radius, border, and shadow language.
- [x] Increase whitespace consistency so dense controls do not visually collapse into each other.
- [x] Improve contrast on metadata text, helper text, and badges without making the UI feel heavy.

## 2. Information Architecture

- [x] Introduce a stronger product hero so the first screen communicates purpose immediately.
- [x] Add top-level system stats so the dashboard has situational awareness at a glance.
- [x] Separate ingestion, library management, query composition, and answer inspection into clearer zones.
- [x] Make the right column feel like the active work area instead of a plain form stack.

## 3. Input Design

- [x] Convert ingestion inputs into individually framed workflows with better labels and helper copy.
- [x] Make primary and secondary buttons visually distinct and consistent.
- [x] Improve textarea and input focus states so active fields are obvious.
- [x] Add prompt shortcuts to reduce blank-state friction in the query composer.
- [x] Expose filter summary and reset actions near the question workflow.

## 4. Library Experience

- [x] Add search within the source library.
- [x] Improve source cards with status, type, path, timestamps, and clearer selection affordances.
- [x] Make the selected-source state visually obvious without relying on tiny controls alone.
- [x] Show meaningful empty and loading states.
- [x] Surface ready/processing/failed states more elegantly.

## 5. Answer Experience

- [x] Add an answer overview with support level and response metrics.
- [x] Improve answer readability with stronger spacing and typography.
- [x] Present claims as distinct evidence-backed units instead of plain stacked text.
- [x] Present citations in richer cards with source metadata and better snippet scanning.
- [x] Preserve a clean empty state before the first query.

## 6. Reliability And UX Polish

- [x] Replace generic network failures with actionable API connectivity messages.
- [x] Support more local frontend origins to reduce `Load failed` issues during local use.
- [x] Keep messaging consistent across ingestion, querying, and source management.
- [x] Maintain responsiveness across desktop and narrower screens.
- [x] Finish with validation through frontend build and regression checks.

# PRD Writing Best Practices
 
Guidelines, pitfalls, and stakeholder communication strategies.
 
## Writing Guidelines
 
### 1. Start with Why
 
Always begin with context and objectives:
 
```markdown
## Background
 
**Problem:** [What problem are we solving?]
**Why Now:** [Why is this the right time?]
**Target Outcome:** [What success looks like]
```
 
### 2. Use Concrete Examples
 
For every abstract concept, provide 1+ concrete examples:
 
```markdown
❌ "The system supports advanced search"
 
✅ "The system supports advanced search:
- Example 1: User searches 'python decorator' → finds relevant notes
- Example 2: User filters by tag '#learning' → shows only tagged notes"
```
 
### 3. Define Acceptance Criteria Clearly
 
Use testable, binary pass/fail criteria:
 
```markdown
**Acceptance Criteria:**
- ✅ When [condition], then [observable outcome]
- ✅ Response time < [X] seconds for [Y] operation
- ✅ UI displays [element] in [state]
```
 
### 4. Maintain Consistency
 
- Use consistent terminology (define in Section 2.3)
- Use consistent formatting (headings, tables, lists)
- Use consistent priority labels (P0/P1/P2, not High/Med/Low)
- Use consistent status markers (✅/❌/⚠️)
### 5. Include Visual Aids
 
**ASCII Mockups:**
```
┌─────────────────────────┐
│ Header                  │
├─────────┬───────────────┤
│ Sidebar │ Main Content  │
│         │               │
└─────────┴───────────────┘
```
 
**Data Tables:**
| Field | Type | Required | Notes |
|-------|------|----------|-------|
| id | string | Yes | UUID |
| title | string | Yes | Max 200 chars |
 
---
 
## Common Pitfalls & Solutions
 
### Pitfall 1: Vague Requirements
 
**Problem:**
```markdown
❌ "The system should be fast"
❌ "UI should look modern"
❌ "Error handling should be robust"
```
 
**Solution:**
```markdown
✅ "API response time < 500ms (P95)"
✅ "UI follows Material Design 3 guidelines with dark/light modes"
✅ "All API errors return structured JSON with error codes, user-friendly messages, and retry logic"
```
 
**Rule:** Use quantifiable, testable specifications.
 
---
 
### Pitfall 2: Feature Creep
 
**Problem:** Starting with MVP, ending with 50 features, none fully built.
 
**Solution:**
1. Ruthlessly prioritize (P0/P1/P2)
2. Time-box each phase
3. Defer P2 explicitly: "Planned for V2"
4. Track scope changes: Require sign-off for new P0/P1
**Template for Deferred Features:**
```markdown
## Explicitly Deferred to V2
 
- ❌ Feature X: [Why not MVP - use case is rare]
- ❌ Feature Y: [Why not MVP - implementation cost high, impact low]
```
 
---
 
### Pitfall 3: Ignoring Edge Cases
 
**Problem:** PRD only describes happy path.
 
**Solution:** For each feature, document:
1. Happy path (primary scenario)
2. Validation failures (invalid input)
3. System errors (API failure, timeout)
4. Concurrent actions & multi-entry triggers (e.g., save debounce + copy-link + manual sync firing together)
5. Empty states (no data to display)
6. Maximum load, extreme formats & heterogeneous mixes (e.g., per-axis hardware limits, mixed heavy + light items in one batch)
7. Quality baseline & purpose-split boundaries (when replacing an existing path, state the quality floor it must match; never solve ops backpressure by silently degrading user-facing quality; distinguish speed-first preview vs fidelity-first export)
8. Non-owner / guest-only access paths (state transitions must still settle when only guests view)
**Template:**
```markdown
#### Edge Cases
 
**Validation Failure:**
- Input: [Invalid data]
- System: [Validation message, prevent submission]
 
**Network Error:**
- Scenario: [API timeout]
- System: [Show retry, preserve user input]
 
**Empty State:**
- Scenario: [No data available]
- System: [Show empty state illustration + CTA]
 
**Maximum Load:**
- Scenario: [1000+ items]
- System: [Pagination, virtualized scrolling]
```
 
---
 
### Pitfall 4: Unclear Acceptance Criteria
 
**Problem:**
```markdown
❌ "Feature should work correctly"
❌ "UI should be intuitive"
```
 
**Solution:** Binary pass/fail criteria.
```markdown
✅ "When user clicks Submit, API call completes in <2s and success message displays"
✅ "Keyboard navigation: Tab key moves focus to next input, Enter submits form"
```
 
**SMART Criteria:**
- **S**pecific: Exact behavior defined
- **M**easurable: Can be objectively verified
- **A**chievable: Technically feasible
- **R**elevant: Directly supports user goal
- **T**estable: QA can write test case
---
 
### Pitfall 5: Assuming Technical Knowledge
 
**Problem:** Using jargon without definition.
```markdown
❌ "Use SSR with ISR for optimal performance"
❌ "Implement CQRS pattern with event sourcing"
```
 
**Solution:** Define terms or use plain language.
```markdown
✅ "Use server-side rendering (SSR) to improve initial page load time"
✅ "Separate read and write operations to optimize database performance (CQRS pattern)"
```
 
**Rule:** Define all acronyms and technical terms in Section 2.3.
 
---
 
### Pitfall 6: Missing "Why"
 
**Problem:** Listing features without justification.
 
**Solution:** Every feature should answer:
- **What** is it?
- **Why** are we building it?
- **Who** benefits?
- **How** does it support business goals?
**Template:**
```markdown
### Feature: [Name]
 
**What:** [1 sentence description]
**Why:** [Problem it solves]
**Who:** [Target user segment]
**Impact:** [Expected outcome]
```
 
---
 
## Stakeholder Communication
 
### Audience-Specific PRD Versions
 
Different stakeholders need different levels of detail:
 
#### 1. Executive Summary (C-Suite, Investors)
 
**Length:** 1-2 pages
 
**Contents:**
- Problem statement
- Solution overview
- Key metrics/KPIs
- Timeline
- Budget
- Risks
#### 2. Product Overview (Product Team, Designers)
 
**Length:** 5-10 pages
 
**Contents:**
- User scenarios (detailed)
- Feature descriptions
- UI/UX requirements
- User flows
- Acceptance criteria
**Focus:** User experience, workflows, edge cases
 
#### 3. Technical Specification (Engineering Team)
 
**Length:** Full PRD + technical appendices
 
**Contents:**
- All feature details
- Data structures
- API specifications
- Performance requirements
- Technical constraints
- Architecture diagrams
**Focus:** Implementation details, testability, maintainability
 
#### 4. Test Plan (QA Team)
 
**Length:** Extracted from PRD
 
**Contents:**
- Feature-by-feature acceptance criteria
- Test cases
- Edge cases
- Performance benchmarks
- Security requirements
**Focus:** What to test, how to verify, pass/fail criteria
 
---
 
## PRD Review Checklist
 
**Clarity & Completeness:**
- [ ] Problem and solution clearly stated
- [ ] All features have user scenarios
- [ ] Priorities explicitly assigned (P0/P1/P2)
- [ ] Acceptance criteria are testable
- [ ] Edge cases documented
**Technical Feasibility:**
- [ ] Tech stack identified and justified
- [ ] Dependencies documented
- [ ] Performance requirements realistic
- [ ] Security requirements addressed
- [ ] Scalability considered
**Stakeholder Alignment:**
- [ ] Business objectives mapped to features
- [ ] User impact quantified
- [ ] Timeline is realistic
- [ ] Resource requirements clear
- [ ] Risks identified with mitigations
**Execution Readiness:**
- [ ] Features can be broken into sprint tasks
- [ ] Acceptance criteria enable QA test creation
- [ ] API contracts defined
- [ ] Monitoring/analytics plan exists
- [ ] Rollout/rollback strategy documented
---
 
## Do's ✅ and Don'ts ❌
 
### Do's ✅
 
1. **Write for Your Audience**
   - Engineering: Full technical detail
   - Design: User scenarios and UI specs
   - Executives: Summary + metrics
2. **Use Concrete Examples**
   - Every abstract concept needs 1+ examples
   - Show actual data structures, API calls, UI states
3. **Define Success Measurably**
   - "Response time < 500ms" not "fast"
   - "95% of users complete onboarding" not "good UX"
4. **Prioritize Ruthlessly**
   - Every feature has P0/P1/P2
   - Justify each P0: "Product fails without this because..."
5. **Document Edge Cases**
   - Empty states, maximum load, errors, concurrent actions
   - Each feature should have 3-5 edge case scenarios
6. **Keep It Updated**
   - PRD is living document
   - Version clearly, maintain update history
### Don'ts ❌
 
1. **Don't Use Ambiguous Language**
   - Avoid: "fast", "modern", "intuitive", "robust"
   - Use: Specific metrics, concrete specifications
2. **Don't Assume Knowledge**
   - Define all acronyms and technical terms
   - Explain the "why" for every decision
3. **Don't Mix Concerns**
   - PRD = WHAT and WHY
   - Technical design doc = HOW
   - Keep them separate (but linked)
4. **Don't Skip Acceptance Criteria**
   - Every feature needs testable pass/fail criteria
   - QA should be able to write tests directly from PRD
5. **Don't Ignore Constraints**
   - Budget, timeline, team size are real limits
   - Document what you CAN'T do due to constraints
6. **Don't Write and Forget**
   - Review PRD with team before implementation
   - Update PRD as decisions evolve
   - Archive old versions clearly

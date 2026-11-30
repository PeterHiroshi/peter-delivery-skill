# Real-World PRD Examples
 
Complete examples from actual PRD development.
 
## Example 1: MVP Feature (P0) - AI-Powered Note Generation
 
```markdown
### 4.1 Feature Module 1: AI-Powered Note Generation (P0)
 
#### 4.1.1 Feature Overview
 
Users can generate structured notes by conversing with an AI assistant in natural language. The AI understands user intent, calls appropriate tools (create_note, edit_note), and renders formatted Markdown notes in real-time.
 
**Key Value:** Eliminates manual note formatting, letting users focus on content.
 
---
 
#### 4.1.2 User Scenarios
 
**Scenario A: Create First Note**
```
1. User context: New user opens app, sees empty canvas
2. User action: Types in chat panel: "Help me take notes on React Hooks"
3. System response: AI asks: "What specifically about React Hooks?"
4. User provides: "useState for state management, useEffect for side effects"
5. System generates: Formatted note with headings, bullet points, code examples
6. User outcome: Structured note appears in main canvas, auto-saved to list
```
 
**Scenario B: Enhance Existing Note**
```
1. User context: Has note on "React Hooks", wants to add more
2. User action: "Add useContext to my React note"
3. System response: AI searches notes, finds match, appends new section
4. User outcome: Note updated with useContext section
```
 
---
 
#### 4.1.3 Priority
 
**P0 (Must Have)**
 
**Justification:** This is the core product differentiator. Without AI note generation, the product has no unique value proposition.
 
---
 
#### 4.1.4 Pre-conditions
 
**User State:**
- User has opened the application
- Chat panel is visible and active
 
**System State:**
- Backend API is operational
- AI service (Gemini 2.0 Flash) is accessible
- Fallback content is pre-loaded (for degraded mode)
 
---
 
#### 4.1.5 Detailed Requirements
 
##### UI/UX Specification
 
**Layout:**
```
┌─────────────────────────────────────────────┐
│ Top Nav Bar                                 │
├──────────┬────────────────────┬─────────────┤
│          │                    │ 💬 AI Chat  │
│ 📝 Notes │   📄 Main Canvas   │ ─────────── │
│ ──────── │   ─────────────    │ User: Help  │
│ [Empty]  │   [Empty State]    │ me take...  │
│          │   or               │             │
│          │   [Rendered Note]  │ AI: What... │
│          │                    │             │
│          │                    │ [Input]     │
│          │                    │ [Send 📤]   │
└──────────┴────────────────────┴─────────────┘
```
 
**Chat Panel States:**
- Default: Input enabled, placeholder "💭 Type your thoughts..."
- Thinking: Animated spinner, text "AI is thinking..."
- Generating: Progress bar, text "Generating note..."
- Error: Red border, error message, retry button
 
##### Functional Logic
 
**Core Flow:**
```typescript
async function handleUserMessage(message: string) {
  setChatState('thinking');
  
  const response = await fetch('/api/chat', {
    method: 'POST',
    body: JSON.stringify({ message, conversationHistory })
  });
  
  const { toolCalls, reply } = await response.json();
  
  if (toolCalls.includes('create_note')) {
    setChatState('generating');
    const note = await createNote(toolCalls.params);
    renderNote(note);
  }
  
  addToChatHistory({ role: 'assistant', content: reply });
  setChatState('default');
}
```
 
##### API Specifications
 
**Endpoint: Generate Note**
```http
POST /api/chat
 
Request:
{
  "message": "Help me take notes on React Hooks",
  "conversationHistory": [...]
}
 
Response (200):
{
  "reply": "I've created a note on React Hooks for you.",
  "toolCalls": [{
    "tool": "create_note",
    "params": {
      "title": "React Hooks",
      "content": "## useState\n\n...",
      "tags": ["React", "Frontend"]
    }
  }],
  "noteId": "note-uuid-123"
}
```
 
---
 
#### 4.1.6 Acceptance Criteria
 
**Success Path:**
- ✅ User types message, clicks Send, AI responds within 5s
- ✅ Generated note renders correctly with Markdown formatting
- ✅ Note auto-saves and appears in left sidebar list
- ✅ Chat history persists during session
**Failure Path:**
- When AI API times out (>8s), fallback template displays within 3s
- When network is offline, error message shows with retry button
- When user input is empty, Send button is disabled
**Edge Cases:**
- Concurrent messages: Queue messages, process sequentially
- Very long input (>500 chars): Show character counter, truncate at limit
- Markdown rendering failure: Show raw text with error notice
---
 
#### 4.1.7 Additional Notes
 
**Performance Requirements:**
- API response: <5s (P95)
- Markdown rendering: <500ms
- Chat scroll: 60fps
**Dependencies:**
- Google Gemini 2.0 Flash API
- Markdown parser: react-markdown + remark-gfm
**Analytics:**
- Track: Messages sent, notes created, fallback trigger rate
- Monitor: API latency, error rate, user drop-off points
**Future Considerations:**
- Voice input (V2)
- Multi-language AI responses (V2)
- Collaborative real-time editing (V3)
```
 
---
 
## Example 2: Urgent Feature (P0) - Internationalization Support
 
```markdown
### 4.7 Feature Module 7: Internationalization Support (P0 URGENT)
 
#### 4.7.1 Feature Overview
 
**Urgent Background:** Demo shipping to Chinese investors in 1 day. No time for video walkthrough. Must support Chinese UI to eliminate language barriers.
 
Frontend supports Chinese (Simplified) and English. System auto-detects browser language, defaults to English. Manual toggle in top-right corner.
 
**Key Value:** Enables Chinese investors to understand product without translation help.
 
---
 
#### 4.7.2 User Scenarios
 
**Scenario A: Chinese Investor First Visit**
```
1. Investor opens demo link
2. Browser language detected: zh-CN
3. All UI text displays in Chinese
4. Investor navigates without language barriers
```
 
**Scenario B: Manual Language Switch**
```
1. User clicks 🌐 icon (top-right)
2. Menu shows: "✓ 中文(简体)" and "English"
3. User selects English
4. All text updates instantly (no page reload)
5. Choice saved to localStorage
```
 
---
 
#### 4.7.3 Priority
 
**P0 (Must Have - URGENT)**
 
**Justification:**
- Hard deadline: Demo in <24 hours
- Blocks investor understanding (no video alternative)
- High impact: Language barrier prevents value comprehension
- No workaround: Investor cannot use product in English
 
---
 
#### 4.7.4 Pre-conditions
 
- i18n library installed (next-intl or react-i18next)
- Translation files created (en-US.json, zh-CN.json)
 
---
 
#### 4.7.5 Detailed Requirements
 
##### Implementation
 
**Library:** next-intl
 
**Detection Logic:**
```typescript
function detectLanguage(): 'zh-CN' | 'en-US' {
  // Priority 1: User manual selection
  const saved = localStorage.getItem('user-language');
  if (saved) return saved as 'zh-CN' | 'en-US';
  
  // Priority 2: Browser language
  const browser = navigator.language;
  if (browser.startsWith('zh')) return 'zh-CN';
  
  // Priority 3: Default
  return 'en-US';
}
```
 
**Translation Files:**
 
```json
// locales/en-US.json
{
  "welcome": {
    "title": "Welcome to Cogitapse AI",
    "getStarted": "Get Started"
  },
  "chat": {
    "placeholder": "Type your thoughts...",
    "send": "Send"
  }
}
 
// locales/zh-CN.json
{
  "welcome": {
    "title": "欢迎使用 Cogitapse AI",
    "getStarted": "开始体验"
  },
  "chat": {
    "placeholder": "输入你的想法...",
    "send": "发送"
  }
}
```
 
---
 
#### 4.7.6 Acceptance Criteria
 
**Success Path:**
- ✅ Browser zh-CN → UI displays Chinese
- ✅ Browser en-US → UI displays English
- ✅ Click 🌐, select language → UI updates instantly (<100ms)
- ✅ Refresh page → language choice persists
**Failure Path:**
- Unsupported browser language → defaults to English
- localStorage full → still allows language change (don't persist)
---
 
#### 4.7.7 Additional Notes
 
**Time Allocation (4 hours):**
- Setup next-intl: 0.5h
- Create translation files: 1h
- Implement switcher UI: 0.5h
- Replace hardcoded strings: 1.5h
- Testing: 0.5h
**Translation Scope (P0 only):**
- ✅ Welcome screen, chat panel, note list, main canvas, bottom nav
- ❌ AI-generated note content (keep original language)
- ❌ Knowledge graph tooltips (demo limitation)
**Dependencies:** None (standalone feature)
 
**Risk:** Translation quality  
**Mitigation:** Native speaker review for key strings
```

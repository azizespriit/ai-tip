# Feature: Dashboard UI

> **Module:** `frontend`  
> **Framework:** Next.js 16 (App Router), TypeScript 5.x, Tailwind CSS 4, shadcn/ui  
> **Port:** `localhost:3000`  
> **LLM Required:** No (frontend only � all LLM calls go through backend API)  
> **Priority:** P0 / P1

---

## Table of Contents

1. [Overview](#1-overview)
2. [Functional Requirements](#2-functional-requirements)
3. [Technical Design](#3-technical-design)
4. [Implementation Details](#4-implementation-details)
5. [Dependencies](#5-dependencies)
6. [Testing Strategy](#6-testing-strategy)
7. [Acceptance Criteria](#7-acceptance-criteria)

---

## 1. Overview

Single-page application (SPA) with dark theme providing security analysts a unified interface for threat intelligence monitoring, chatbot interaction, IOC exploration, ticket management, and architecture administration. Uses React Query for server state, Zustand for client state, and SSE for real-time chatbot streaming. Fully responsive with WCAG 2.1 AA accessibility.

---

## 2. Functional Requirements

| ID       | Requirement                                               | Priority |
| -------- | --------------------------------------------------------- | -------- |
| FR-UI-01 | Login / Register pages with JWT auth                      | P0       |
| FR-UI-02 | Dashboard home with stat cards and recent threats         | P0       |
| FR-UI-03 | Chatbot page with SSE streaming and source attribution    | P0       |
| FR-UI-04 | Threat Radar: filterable article list with severity cards | P0       |
| FR-UI-05 | Threat Detail: scores breakdown, IOCs, CVEs, remediation  | P0       |
| FR-UI-06 | IOC Explorer: searchable/sortable table                   | P1       |
| FR-UI-07 | Tickets page: status/severity filters, Trello link        | P1       |
| FR-UI-08 | Settings: profile, architecture upload, integrations      | P1       |
| FR-UI-09 | Dark theme with severity color coding                     | P0       |
| FR-UI-10 | Mobile responsive (breakpoints: 768px, 1024px)            | P1       |

---

## 3. Technical Design

### 3.1 Route Map

| Route                     | Page           | Auth Required | Layout                |
| ------------------------- | -------------- | ------------- | --------------------- |
| `/login`                  | Login          | No            | Auth layout           |
| `/register`               | Register       | No            | Auth layout           |
| `/dashboard`              | Dashboard Home | Yes           | Main layout (sidebar) |
| `/dashboard/chatbot`      | Chatbot        | Yes           | Main layout           |
| `/dashboard/threats`      | Threat Radar   | Yes           | Main layout           |
| `/dashboard/threats/[id]` | Threat Detail  | Yes           | Main layout           |
| `/dashboard/iocs`         | IOC Explorer   | Yes           | Main layout           |
| `/dashboard/tickets`      | Tickets        | Yes           | Main layout           |
| `/dashboard/settings`     | Settings       | Yes           | Main layout           |

### 3.2 State Management

**Zustand Stores (client state):**

| Store                  | State                                        | Purpose                     |
| ---------------------- | -------------------------------------------- | --------------------------- |
| `useAuthStore`         | `token`, `user`, `isAuthenticated`           | JWT auth flow, auto-refresh |
| `useArchitectureStore` | `hasArchitecture`, `uploadStatus`, `profile` | Upload state, profile data  |

**React Query (server state):**

| Hook              | Endpoint                              | Stale Time |
| ----------------- | ------------------------------------- | ---------- |
| `useThreats`      | GET /api/v1/cti/articles              | 2 min      |
| `useThreatDetail` | GET /api/v1/cti/articles/{id}         | 5 min      |
| `useThreatScores` | GET /api/v1/scoring/article/{id}      | 5 min      |
| `useIOCs`         | GET /api/v1/iocs                      | 2 min      |
| `useTickets`      | GET /api/v1/tickets                   | 1 min      |
| `useRemediation`  | GET /api/v1/remediations/article/{id} | 10 min     |
| `useChatSessions` | GET /api/v1/chat/sessions             | 30 sec     |

### 3.3 API Client

```typescript
// lib/api-client.ts
// Axios-based with:
// - JWT Bearer token from useAuthStore
// - 401 interceptor ? attempt token refresh
// - Refresh fails ? logout + redirect to /login
// - Base URL: process.env.NEXT_PUBLIC_API_URL
```

### 3.4 Component Architecture

```
app/
+-- (auth)/
�   +- login/page.tsx
�   +- register/page.tsx
+-- dashboard/
�   +- layout.tsx          ? Sidebar + TopBar wrapper
�   +- page.tsx            ? Dashboard Home
�   +- chatbot/page.tsx
�   +- threats/
�   �   +- page.tsx        ? Threat Radar
�   �   +- [id]/page.tsx   ? Threat Detail
�   +- iocs/page.tsx
�   +- tickets/page.tsx
�   +- settings/page.tsx
components/
+-- ui/                    ? shadcn/ui primitives
+-- layout/
�   +- Sidebar.tsx
�   +- TopBar.tsx
�   +- MobileSidebar.tsx
+-- dashboard/
�   +- StatCard.tsx
�   +- RecentThreats.tsx
+-- threats/
�   +- ThreatCard.tsx
�   +- ThreatFilters.tsx
�   +- ScoreBreakdown.tsx
�   +- IOCTable.tsx
�   +- CVECard.tsx
�   +- RemediationPanel.tsx
+-- chatbot/
�   +- SessionList.tsx
�   +- ChatArea.tsx
�   +- MessageBubble.tsx
�   +- SourceAttribution.tsx
+-- tickets/
�   +- TicketCard.tsx
�   +- TicketFilters.tsx
+-- settings/
    +- ProfileForm.tsx
    +- ArchitectureUpload.tsx
    +- IntegrationConfig.tsx
```

---

## 4. Implementation Details

### 4.1 Design System

**Color Palette (Dark Theme):**

| Token                 | Value                | Usage                  |
| --------------------- | -------------------- | ---------------------- |
| `--background`        | slate-950 (#020617)  | Page background        |
| `--card`              | slate-900 (#0f172a)  | Card surfaces          |
| `--border`            | slate-800 (#1e293b)  | Borders, dividers      |
| `--text-primary`      | slate-50 (#f8fafc)   | Primary text           |
| `--text-secondary`    | slate-400 (#94a3b8)  | Secondary text         |
| `--accent`            | indigo-500 (#6366f1) | Primary actions, links |
| `--severity-critical` | red-500 (#ef4444)    | CRITICAL badges        |
| `--severity-high`     | orange-500 (#f97316) | HIGH badges            |
| `--severity-medium`   | yellow-500 (#eab308) | MEDIUM badges          |
| `--severity-low`      | green-500 (#22c55e)  | LOW badges             |

**Typography:**

- Body: Inter (sans-serif)
- Code/IOCs: JetBrains Mono (monospace)
- Sizes: text-sm (14px), text-base (16px), text-lg (18px), text-xl (20px)

### 4.2 Page Specifications

#### Dashboard Home

- **StatCards row:** New threats today, HIGH/CRITICAL count, Open tickets, Architecture status
- **Recent Threats:** Last 10 articles with severity badge, title, source, score
- **Architecture Status:** Upload CTA if missing, profile summary if uploaded
- **Quick Actions:** View all threats, Open chatbot, Manage tickets

#### Chatbot Page

- **Left panel (25%):** Session list (title, date, message count), New Session button
- **Right panel (75%):** Message history + input
- **SSE Streaming:**
  ```
  EventSource ? /api/v1/chat/sessions/{id}/stream
  event: token    ? append to current response
  event: sources  ? show source attribution chips
  event: done     ? finalize response, enable input
  event: error    ? show error toast
  ```
- **Source Attribution:** Clickable chips showing article/chunk references with relevance score
- **No-Architecture State:** Banner prompting user to upload architecture file first

#### Threat Radar

- **Filters bar:** Severity (multi-select), Category tags, Source, Date range, Search text
- **Card grid:** ThreatCard components sorted by combined severity (desc)
- **ThreatCard:** Title, source, date, severity badge, relevance/risk mini-bars, top IOC count, category tags

#### Threat Detail

- **Score Section:** Two gauge charts (relevance, risk) + component breakdown table
- **Matched Assets:** Table of matched architecture assets with match type/confidence
- **IOC Table:** Type, value (monospace), confidence, first seen, context
- **CVE Cards:** CVE ID, CVSS score (color-coded), EPSS probability, KEV status
- **Remediation Panel:** Generated markdown with section headers, Edit button, Regenerate button
- **Ticket Section:** Create ticket button, existing ticket status

#### IOC Explorer

- **Full-width table:** Type, value, article link, source, first seen, last seen, confidence
- **Filters:** Type dropdown, text search, date range
- **Sort:** By any column
- **Export:** CSV/JSON download (Analyst+ role)

#### Tickets Page

- **Filters:** Status (open, in_progress, done), Severity, Date range
- **TicketCard:** Title, severity badge, status badge, due date, Trello link (external)
- **Stats header:** Open count, In Progress count, Overdue count

#### Settings Page

- **Profile tab:** Name, email, password change
- **Architecture tab:** Upload new file, view current profile summary, re-upload
- **Integrations tab:** Trello configuration (API key, token, board ID), connection test

### 4.3 TypeScript Interfaces

```typescript
interface User {
  id: string;
  email: string;
  full_name: string;
  role: "viewer" | "analyst" | "admin";
}

interface CTIArticle {
  id: string;
  title: string;
  url: string;
  source_name: string;
  published_at: string;
  severity: "low" | "medium" | "high" | "critical";
  relevance_score: number;
  risk_score: number;
  category_tags: string[];
  ioc_count: number;
  cve_count: number;
}

interface CTIArticleDetail extends CTIArticle {
  cleaned_content: string;
  iocs: IOC[];
  cves: CVE[];
  attack_techniques: ATTACKTechnique[];
  matched_assets: MatchedAsset[];
  remediation?: Remediation;
  score_breakdown: ScoreBreakdown;
}

interface IOC {
  id: string;
  type: string;
  value: string;
  confidence: number;
  source_model: string;
  context: string;
  first_seen: string;
}

interface ThreatScore {
  relevance_score: number;
  risk_score: number;
  severity: string;
  relevance_details: Record<string, ComponentScore>;
  risk_details: Record<string, ComponentScore>;
  explanation: string;
}

interface Ticket {
  id: string;
  article_id: string;
  title: string;
  status: "open" | "in_progress" | "done" | "archived";
  severity: string;
  due_date: string;
  external_url?: string;
  created_at: string;
}

interface ChatSession {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceAttribution[];
  created_at: string;
}
```

### 4.4 Responsive Breakpoints

| Breakpoint          | Layout                                        |
| ------------------- | --------------------------------------------- |
| < 768px (Mobile)    | Sidebar hidden, hamburger menu, single column |
| 768�1024px (Tablet) | Sidebar collapsed (icons only), 2-column grid |
| > 1024px (Desktop)  | Full sidebar, 3-column grid where applicable  |

### 4.5 Error Handling

| HTTP Status | User Message       | Action                              |
| ----------- | ------------------ | ----------------------------------- |
| 401         | Session expired    | Auto-refresh token, logout if fails |
| 403         | Permission denied  | Show inline error                   |
| 404         | Resource not found | Show empty state                    |
| 422         | Validation error   | Show field-level errors             |
| 429         | Rate limited       | Show retry countdown                |
| 500         | Server error       | Show error toast + retry button     |

Per-section error boundaries prevent full-page crashes.

### 4.6 UX Flows

**First-Time User:**

```
Register ? Login ? Dashboard (empty state)
  ? "Upload Architecture" CTA
  ? Upload file ? Processing indicator
  ? Profile generated ? Dashboard populated
  ? "Explore Threats" or "Open Chatbot"
```

**Threat Investigation:**

```
Dashboard ? Threat Radar (browse/filter)
  ? Click article ? Threat Detail
  ? Review scores + IOCs + CVEs
  ? View remediation (auto-generated)
  ? Create ticket (if needed)
  ? Or: Open Chatbot ? Ask about threat
```

---

## 5. Dependencies

| Dependency               | Purpose                                 |
| ------------------------ | --------------------------------------- |
| Next.js 16               | React framework, App Router, SSR        |
| TypeScript 5             | Type safety                             |
| Tailwind CSS 4           | Utility-first styling                   |
| shadcn/ui                | Accessible UI component primitives      |
| React Query 5 (TanStack) | Server state management                 |
| Zustand 5                | Client state management                 |
| Axios                    | HTTP client with interceptors           |
| Recharts / Chart.js      | Score gauge charts, stat visualizations |
| EventSource API          | SSE streaming for chatbot               |

---

## 6. Testing Strategy

| Test                | Type        | Description                                      |
| ------------------- | ----------- | ------------------------------------------------ |
| Login flow          | E2E         | Register ? login ? dashboard redirect            |
| JWT refresh         | Integration | Token expires ? auto-refresh ? continued session |
| Dashboard rendering | Component   | StatCards display correct values                 |
| Threat list filters | Component   | Severity/category filters work correctly         |
| Threat detail       | Component   | Scores, IOCs, CVEs, remediation render           |
| Chatbot SSE         | Integration | Messages stream token-by-token                   |
| Source attribution  | Component   | Source chips display and are clickable           |
| IOC table           | Component   | Sorting, filtering, pagination                   |
| Ticket creation     | Integration | Create button ? Trello card + local ticket       |
| Architecture upload | Integration | File upload ? progress ? profile display         |
| Responsive layout   | Visual      | Mobile/tablet/desktop breakpoints                |
| Accessibility       | A11y        | Keyboard navigation, screen reader labels        |
| 401 handling        | Integration | Token expiry ? refresh ? seamless or logout      |
| Error boundaries    | Component   | Section error doesn't crash page                 |

---

## 7. Acceptance Criteria

- [ ] Login/register functional with JWT auth
- [ ] Dashboard shows stat cards with real-time data
- [ ] Chatbot streams responses via SSE with source attribution
- [ ] Threat Radar displays filterable, sortable article list
- [ ] Threat Detail shows full score breakdown + IOCs + CVEs + remediation
- [ ] IOC Explorer table with search, filter, sort, export
- [ ] Tickets page shows status/severity with Trello links
- [ ] Settings page supports profile edit, architecture upload, Trello config
- [ ] Dark theme consistent across all pages
- [ ] Responsive at 768px and 1024px breakpoints
- [ ] Error states handled gracefully per section
- [ ] WCAG 2.1 AA accessibility (keyboard nav, contrast, labels)


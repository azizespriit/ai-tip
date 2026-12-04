# Feature: Authentication & RBAC

> **Module:** `auth`  
> **API Prefix:** `/api/v1/auth`  
> **LLM Required:** No  
> **Priority:** P0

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

JWT-based authentication system with role-based access control (RBAC), refresh token rotation, bcrypt password hashing, and Redis-backed rate limiting. Supports three user roles (Admin, Analyst, Viewer) with granular permission enforcement on every API endpoint.

---

## 2. Functional Requirements

| ID         | Requirement                                                | Priority |
| ---------- | ---------------------------------------------------------- | -------- |
| FR-AUTH-01 | Email/password registration with validation                | P0       |
| FR-AUTH-02 | Login returns JWT access token + sets refresh cookie       | P0       |
| FR-AUTH-03 | Access token refresh via HttpOnly cookie + CSRF header     | P0       |
| FR-AUTH-04 | Logout revokes refresh token                               | P0       |
| FR-AUTH-05 | RBAC enforcement on every endpoint                         | P0       |
| FR-AUTH-06 | Login rate limiting (5 attempts / 15 min per IP)           | P0       |
| FR-AUTH-07 | Account lockout after 5 failed logins (900s cooldown)      | P0       |
| FR-AUTH-08 | Refresh token theft detection (revoke all on reuse)        | P1       |
| FR-AUTH-09 | Admin can manage users (activate/deactivate, change roles) | P1       |

---

## 3. Technical Design

### 3.1 Architecture / Data Flow

```
Client (Login Request)
  �
  ?
POST /auth/login
  �
  +-- Validate email + password (bcrypt verify)
  +-- Check rate limit (Redis: ratelimit:login:{ip})
  +-- Check account lockout (Redis: lockout:{user_id})
  �
  +-- On success:
  �   +-- Generate access token (JWT HS256, 15-min expiry)
  �   +-- Generate refresh token (JWT, 7-day expiry)
  �   +-- Hash refresh token ? store in DB (refresh_tokens)
  �   +-- Set HttpOnly cookie (refresh token)
  �   +-- Set readable cookie (CSRF token)
  �   +-- Return { access_token, token_type, expires_in, user }
  �
  +-- On failure:
      +-- Increment rate limit counter
      +-- Increment failed_login_attempts on user
      +-- Return 401 (generic "Invalid credentials")
```

```
Client (Token Refresh)
  �
  ?
POST /auth/refresh
  �
  +-- Read refresh token from HttpOnly cookie
  +-- Read CSRF token from X-CSRF-Token header
  +-- Validate CSRF (cookie value == header value)
  +-- Verify JWT signature + expiry
  +-- Lookup hashed token in DB
  �
  +-- Token valid + not revoked:
  �   +-- Revoke old refresh token
  �   +-- Issue new access + refresh tokens
  �   +-- Return new tokens
  �
  +-- Token already revoked (theft detected):
      +-- Revoke ALL refresh tokens for user
      +-- Return 401 (force re-login)
```

### 3.2 API Endpoints

| Method | Path                    | Auth          | Request Body                     | Response                                                       |
| ------ | ----------------------- | ------------- | -------------------------------- | -------------------------------------------------------------- |
| POST   | `/api/v1/auth/register` | Public        | `{ email, password, full_name }` | `201 { user }`                                                 |
| POST   | `/api/v1/auth/login`    | Public        | `{ email, password }`            | `200 { access_token, token_type, expires_in, user }` + cookies |
| POST   | `/api/v1/auth/refresh`  | Cookie + CSRF | �                                | `200 { access_token, token_type, expires_in }` + new cookies   |
| POST   | `/api/v1/auth/logout`   | Bearer        | �                                | `200 { message }`                                              |
| GET    | `/api/v1/auth/me`       | Bearer        | �                                | `200 { user }`                                                 |

### 3.3 Database Schema

**Table: `users`**

| Column          | Type         | Constraints                                                         |
| --------------- | ------------ | ------------------------------------------------------------------- |
| id              | UUID         | PK, default gen_random_uuid()                                       |
| email           | VARCHAR(255) | NOT NULL, UNIQUE                                                    |
| hashed_password | VARCHAR(255) | NOT NULL                                                            |
| full_name       | VARCHAR(255) | NOT NULL                                                            |
| role            | VARCHAR(20)  | NOT NULL, CHECK IN ('admin', 'analyst', 'viewer'), DEFAULT 'viewer' |
| is_active       | BOOLEAN      | NOT NULL, DEFAULT TRUE                                              |
| created_at      | TIMESTAMPTZ  | NOT NULL, DEFAULT NOW()                                             |
| updated_at      | TIMESTAMPTZ  | NOT NULL, DEFAULT NOW()                                             |

**Table: `refresh_tokens`**

| Column     | Type         | Constraints                      |
| ---------- | ------------ | -------------------------------- |
| id         | UUID         | PK                               |
| user_id    | UUID         | FK ? users(id) ON DELETE CASCADE |
| token_hash | VARCHAR(255) | NOT NULL, UNIQUE                 |
| expires_at | TIMESTAMPTZ  | NOT NULL                         |
| revoked    | BOOLEAN      | NOT NULL, DEFAULT FALSE          |
| created_at | TIMESTAMPTZ  | NOT NULL, DEFAULT NOW()          |

### 3.4 RBAC Permission Matrix

| Resource                     | Viewer | Analyst | Admin |
| ---------------------------- | ------ | ------- | ----- |
| View dashboard, stats        | ?     | ?      | ?    |
| View threat list, details    | ?     | ?      | ?    |
| View IOCs                    | ?     | ?      | ?    |
| Upload architecture          | ?     | ?      | ?    |
| Use chatbot                  | ?     | ?      | ?    |
| Create/manage tickets        | ?     | ?      | ?    |
| View remediations            | ?     | ?      | ?    |
| Edit remediations            | ?     | ?      | ?    |
| Configure feeds/integrations | ?     | ?      | ?    |
| Manage users                 | ?     | ?      | ?    |
| Trigger manual ingestion     | ?     | ?      | ?    |

---

## 4. Implementation Details

### 4.1 Password Hashing

- Algorithm: bcrypt
- Cost factor: 12 (~250 ms per hash)
- Library: `passlib[bcrypt]` or `bcrypt` directly
- Never store plaintext, never log passwords

### 4.2 JWT Token Structure

**Access Token Payload:**

```json
{
  "sub": "user-uuid",
  "role": "analyst",
  "email": "user@example.com",
  "jti": "unique-token-id",
  "iat": 1234567890,
  "exp": 1234568790
}
```

- Algorithm: HS256
- Secret: `JWT_SECRET_KEY` from `.env`
- Expiry: 15 minutes

**Refresh Token:**

- Same JWT structure but 7-day expiry
- Stored as SHA-256 hash in `refresh_tokens` table
- One-time use: revoked after each refresh

### 4.3 Rate Limiting (Redis)

```
Key:     ratelimit:login:{client_ip}
Type:    Counter with TTL
TTL:     900 seconds (15 minutes)
Limit:   5 attempts

On each login attempt:
  count = INCR ratelimit:login:{ip}
  if count == 1: EXPIRE key 900
  if count > 5: return 429 Too Many Requests
```

### 4.4 Account Lockout (Redis)

```
Key:     lockout:{user_id}
Type:    Flag with TTL
TTL:     900 seconds (15 minutes)

After 5 consecutive failed logins:
  SET lockout:{user_id} 1 EX 900
  Return 423 Locked

On each login attempt:
  if EXISTS lockout:{user_id}: return 423
```

### 4.5 CSRF Protection

- **Refresh cookie:** `aitip_refresh_token`, HttpOnly, SameSite=Lax, Secure (prod)
- **CSRF cookie:** `aitip_csrf_token`, readable by JavaScript, SameSite=Lax
- **Validation:** On `/auth/refresh`, compare CSRF cookie value with `X-CSRF-Token` request header
- Both cookies set on login, cleared on logout

### 4.6 Error Responses

| Status | Condition                  | Response                                                                           |
| ------ | -------------------------- | ---------------------------------------------------------------------------------- |
| 400    | Invalid input (validation) | `{ "detail": "Validation error", "error_code": "VALIDATION_ERROR" }`               |
| 401    | Invalid credentials        | `{ "detail": "Invalid email or password", "error_code": "INVALID_CREDENTIALS" }`   |
| 401    | Expired token              | `{ "detail": "Token expired", "error_code": "TOKEN_EXPIRED" }`                     |
| 403    | Insufficient role          | `{ "detail": "Insufficient permissions", "error_code": "FORBIDDEN" }`              |
| 409    | Email already exists       | `{ "detail": "Email already registered", "error_code": "EMAIL_EXISTS" }`           |
| 423    | Account locked             | `{ "detail": "Account locked. Try again later.", "error_code": "ACCOUNT_LOCKED" }` |
| 429    | Rate limit exceeded        | `{ "detail": "Too many login attempts", "error_code": "RATE_LIMITED" }`            |

---

## 5. Dependencies

| Dependency          | Purpose                              |
| ------------------- | ------------------------------------ |
| PostgreSQL          | User storage, refresh tokens         |
| Redis               | Rate limiting, account lockout       |
| bcrypt / passlib    | Password hashing                     |
| python-jose / PyJWT | JWT creation and verification        |
| FastAPI Depends()   | Dependency injection for auth checks |

---

## 6. Testing Strategy

| Test                        | Type        | Description                                 |
| --------------------------- | ----------- | ------------------------------------------- |
| Register valid user         | Unit        | Returns 201, user created in DB             |
| Register duplicate email    | Unit        | Returns 409                                 |
| Login valid credentials     | Unit        | Returns access token + sets cookies         |
| Login invalid password      | Unit        | Returns 401, increments fail count          |
| Login rate limit            | Integration | 6th attempt in 15 min returns 429           |
| Account lockout             | Integration | 5 failures trigger 423, clears after 900s   |
| Refresh token rotation      | Integration | Old token revoked, new token issued         |
| Refresh token reuse (theft) | Integration | All tokens revoked, returns 401             |
| RBAC viewer access          | Unit        | Viewer can GET threats, cannot POST tickets |
| RBAC admin access           | Unit        | Admin can manage users, configure settings  |
| Expired access token        | Unit        | Returns 401 with TOKEN_EXPIRED              |

---

## 7. Acceptance Criteria

- [ ] Users can register with email/password and receive a JWT on login
- [ ] Access tokens expire in 15 minutes; refresh tokens rotate correctly
- [ ] RBAC enforced: Viewer cannot upload architecture or create tickets
- [ ] Login rate limiting blocks after 5 attempts per IP within 15 minutes
- [ ] Account lockout activates after 5 consecutive failed logins
- [ ] Refresh token reuse triggers theft detection (all tokens revoked)
- [ ] Admin can activate/deactivate users and change roles
- [ ] All passwords stored as bcrypt hashes (cost 12)
- [ ] CSRF protection validates on token refresh
- [ ] No credentials appear in logs or API responses


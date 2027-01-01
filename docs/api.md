# KnowledgeHQ API

Open [Swagger UI](http://localhost:8080/api/docs) for request schemas or download the [OpenAPI document](http://localhost:8080/api/openapi.json). All paths below are relative to `http://localhost:8080/api`.

## From login to a citation

1. Send JSON credentials to `POST /auth/login`. Use the returned token in `Authorization: Bearer <access_token>`.
2. Submit a multipart file and visibility to `POST /documents`. HTTP 202 means the worker has work queued.
3. Poll `GET /documents/{id}` until the status reaches `indexed` or `failed`. Check the worker logs on failure.
4. Send `{"question":"How soon must I submit an expense claim?"}` to `POST /chat`. Use a citation's document and chunk IDs to fetch the passage. Access is checked again on each request.

## Routes

| Method/path | Purpose | Authorization |
|---|---|---|
| POST /auth/register | Create tenant or redeem invitation | Public, rate limited |
| POST /auth/login | Obtain expiring access token | Public, rate limited |
| GET /auth/me | Current user | Active user |
| GET /organization | Read current tenant | Active user |
| PATCH /organization | Rename current tenant | Admin |
| GET /users | List tenant members | Admin |
| POST /users/invite | Create one-time token for email and role | Admin |
| PATCH /users/{id} | Activate/deactivate or change role | Admin, same tenant; not self |
| GET /documents | List allowed documents | Active user, ACL |
| POST /documents | Multipart `file`, `visibility` | Active user, quota |
| GET /documents/{id} | Processing status/metadata | ACL |
| GET /documents/{id}/download | Private original file | ACL |
| GET /documents/{id}/passages/{chunk_id} | Reauthorized original extracted text and locator | Matching indexed chunk and document ACL |
| POST /documents/{id}/reindex | Queue a new indexing job | Owner/admin |
| DELETE /documents/{id} | Revoke access/delete vectors; 204 after physical cleanup, 202 if cleanup queued | Owner/admin |
| GET /conversations | User conversation list | Owner |
| GET /conversations/{id} | Conversation messages | Owner; citations reauthorized |
| POST /chat | `{question, conversation_id?}` | Active user, quota |
| DELETE /conversations/{id} | Clear chat | Owner |
| POST /messages/{id}/feedback | `{helpful: boolean}` | Conversation owner |
| GET /dashboard | Accessible document counts, question totals, admin member count | Active user |
| GET /analytics | Day range, date range, optional allowed user and tenant | Self or admin tenant |
| GET /health | Database liveness | Public, no internal details |

Document status values: `uploaded`, `processing`, `indexed`, `failed`. Visibility values: `organization`, `management`, `private`. Roles: `admin`, `manager`, `employee`. Chat citation object includes retrieved chunk ID, document ID/name, locator, excerpt, cosine similarity, numbered reference and verbatim supporting quotes. Unknown or unauthorized IDs are rejected or not found; missing evidence or failed verification triggers abstention. Provider failure returns sanitized 503; provider rate limiting supplies `Retry-After`. Uploaded objects are private, and a deletion request with 202 revokes access immediately but indicates physical cleanup is pending.

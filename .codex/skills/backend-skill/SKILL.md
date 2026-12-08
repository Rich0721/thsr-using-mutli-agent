---
name: backend-skill
description: 提供後端開發共通規範，適用於多種後端專案。協助不同代理人作業時，應遵循既有專案架構、分層責任、資料存取、錯誤處理、Logging、Validation、Dependency 與 Unit Test 規範。
---

# Backend Standard

## Overview
根據專案所使用的程式語言，應優先遵循其語言標準或對應的技能(Skills)規範，但是後端開發應根據此架構進行設計與實作，以確保專案的一致性與可維護性。

## 使用規範
當使用者呼叫使用後端API時，應遵循以下規範：

- 所有 API 呼叫應使用 HTTP 標準方法（GET、POST、PUT、DELETE 等）。
- 請求參數應明確定義，並進行必要的驗證。
- 回傳結果應包含 HTTP Status，並以 JSON 格式提供資料。
- 錯誤處理應統一，並提供明確的錯誤訊息與錯誤碼。
- 不應直接回傳資料庫物件，應透過 DTO 或 Response Model 進行轉換。
- Dependency Direction：`HTTP Request -> Controller / Router -> Validation -> Service -> Repository -> Database`
- 資料庫的操作應透過`Service`呼叫 Repository 進行，並且相關`Transaction`應由 Service 層負責管理。

## Project Structure
如果開發者未提出專案結構，建議遵循以下範例：

```text
backend_project/
├── src/
│   ├── __init__.py
│   ├── routers.py
│   │
│   ├── constants/
│   │   ├── __init__.py
│   │   └── example_constant.py
│   │
│   ├── objects/
│   │   ├── ro/
│   │   │   ├── __init__.py
│   │   │   └── example_ro.py
│   │   ├── bo/
│   │   │   ├── __init__.py
│   │   │   └── example_bo.py
│   │   └── __init__.py
│   │
│   ├── controllers/
│   │   ├── __init__.py
│   │   └── example_controller.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   └── example_service.py
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── example_repository.py
│   │
│   └── utils/
│       ├── __init__.py
│       └── example_util.py
│
├── tests/
│   ├── controllers/
│   ├── services/
│   ├── repositories/
│   └── utils/
│
├── config/
│   ├── __init__.py
│   └── database.py
│
├── requirements.txt
└── main.py
```

## Layer Responsibilities

### Controller / Router

Controller / Router 負責處理 Application Boundary。

主要責任：

- 接收 Request。
- Request Parameter Parsing。
- Request Validation。
- Authentication / Authorization Hook。
- 呼叫 Service。
- 將 Service Result 轉換成 Response。
- 設定 HTTP Status。
- 設定 Response Header。

Controller 不應負責：

- Business Logic。
- Database Query。
- Transaction Control。
- 複雜資料轉換。
- 重複 Service 已經提供的 Validation。

### Service

Service 負責 Business Logic 與 Application Workflow。

主要責任：

- Business Rule。
- Workflow Control。
- 呼叫 Repository。
- 呼叫其他 Service。
- Business Validation。
- Transaction Boundary（依 Existing Architecture）。
- Domain Error 處理。

例如：

```python
class UserService:

    def create_user(self, user_data):
        existing_user = self.user_repository.get_by_email(
            user_data.email
        )

        if existing_user:
            raise DuplicateUserError()

        return self.user_repository.create(user_data)
```

Service 不應：

- 直接建立 HTTP Response。
- 依賴 Flask `request`。
- 依賴 FastAPI `Request`。
- 依賴 Django HttpRequest，除非 Existing Architecture 明確如此設計。
- 在多個 Service 重複相同 Business Rule。


### Repository

Repository 負責 Data Access。

主要責任：

- Database Query。
- Insert。
- Update。
- Delete。
- ORM Query。
- Query Result Mapping。
- Database-specific Operation。

Repository 不應負責：

- HTTP Status。
- HTTP Response。
- Business Workflow。
- 與 Database 無關的 Business Rule。

例如：

```python
class UserRepository:

    def get_by_email(self, email):
        ...

    def create(self, user):
        ...
```

如果 Existing Repository 已經存在：

```text
get_by_email()
```

不得新增：

```text
find_user_by_email()
```

來完成完全相同的行為。

應優先 Reuse Existing Repository Method。

### Object / DTO / Schema

資料物件應依照 Existing Project Convention 使用。

可能包含：

- Request Object
- Response Object
- DTO
- Schema
- Business Object
- Read Object
- ORM Model

資料物件應具有明確責任。

避免一個 Object 同時負責：

```text
HTTP Request
+
Business Logic
+
Database Model
```

除非 Framework 或 Existing Architecture 本身如此設計。

### Utility

Utility 僅用於：

- 通用 Formatter。
- Parser。
- Converter。
- Stateless Helper。
- 可被多個 Feature 重複使用的 Common Function。

Utility 不應包含：

```text
Feature-specific Business Logic
```

例如：

不建議：

```python
utils/user_util.py

def create_user():
    ...
```

應優先：

```text
UserService.create_user()
```

### Validation

Validation 分為不同責任。

#### Request Validation

例如：

- Required Field。
- Data Type。
- String Length。
- Format。
- Enum Value。

通常位於：

```text
Controller / Schema / DTO
```

依 Framework Convention 決定。

#### Business Validation

例如：

```text
Email 是否已被使用
User 是否有權執行此操作
Order 是否可以取消
```

應位於：

```text
Service
或
Domain Layer
```

不得只因為方便，把所有 Validation 都集中在 Controller。

### Error Handling

應優先使用 Existing Project 的 Error Handling Pattern。

例如：

```text
Repository Error
      ↓
Service / Domain Error
      ↓
Controller Error Mapping
      ↓
HTTP Response
```

Business Error 應使用明確 Exception。

例如：

```python
class DuplicateUserError(Exception):
    pass
```

避免：

```python
raise Exception("user error")
```

如果 Existing Project 已經有：

```text
BaseApplicationError
BusinessError
NotFoundError
ValidationError
```

應優先使用 Existing Error Hierarchy。

### Logging

Logging 應使用 Existing Project Logging Framework。

禁止使用：

```python
print()
```

處理正式系統 Logging。

Logging 應包含必要 Context。

例如：

```text
user_id
request_id
job_id
task_id
operation
```

避免記錄：

- Password
- Access Token
- Secret
- Personal Sensitive Data
- 完整 Credential

Error Logging 應保留足夠資訊協助 Debug，但不得洩漏 Sensitive Data。

### Database

Database 操作應透過 Existing Data Access Pattern。

例如：

```text
Repository
ORM
DAO
Query Service
```

依 Existing Architecture 決定。

不得因 Requirement 很小就直接在 Controller 執行 SQL。

### Transaction

需要多筆 Database Operation 保持一致性時，必須考慮 Transaction。

例如：

```text
Create Order
    ↓
Create Order Items
    ↓
Update Inventory
```

如果其中任何一個步驟失敗：

```text
Rollback
```

Transaction Boundary 應依 Existing Project Convention 設計。

通常優先位於：

```text
Service Layer
```

但如果 Existing Framework / Architecture 已經有明確 Transaction Pattern，應沿用 Existing Pattern。

### Query Rules

Query 設計時應考慮：

- Existing Index。
- Query Count。
- N+1 Query。
- Pagination。
- Large Dataset。
- Batch Query。
- Transaction。
- Lock。

不要為了理論上的 Performance 提前進行無需求依據的 Optimization。

只有 Requirement 或 Existing Performance Problem 需要時，才進行額外 Optimization。

### Configuration

Configuration 應優先使用 Existing Project Configuration Pattern。

例如：

```text
Environment Variable
Config File
Settings Module
Secret Manager
```

禁止：

```python
DATABASE_PASSWORD = "password123"
```

Sensitive Configuration 不得 Hard Code。

新增 Environment Variable 時：

Implementation Plan 應說明：

```text
Configuration:
NEW_VARIABLE_NAME

Purpose:
...

Default:
...

Required:
Yes / No
```
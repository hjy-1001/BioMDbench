本文档整理了开发者可能用到的后端 API 接口。

---
认证方式
所有接口都需要在 Header 中携带 Token：
Authorization: Bearer <your_token>
或直接：
Authorization: <your_token>
通过登录接口获取token：
账号密码登录
curl -X POST 'https://your-domain.com/api/login' \
    -H 'Content-Type: application/json' \
    -d '{
      "username": "你的用户名",
      "password": "你的密码"
    }'
  返回的 jwt 字段就是你的 token。

---
目录
1. 开发者调试任务
2. 应用管理
3. 应用授权
4. 工具箱管理
5. 镜像/SIF 管理
6. 知识库管理
7. 实名认证
8. 任务统计
9. 异步任务
10. 普通任务 API
11. 文件管理

---
1. 开发者调试任务
1.1 获取调试任务列表
获取当前开发者的调试任务列表。
请求
GET /api/dev/tasks
Query 参数
参数
类型
必填
说明
type
string
否
任务类型，默认 agent
toolbox
string
否
按工具箱名称筛选
version
string
否
按工具箱版本筛选
curl 示例
curl -X GET 'https://your-domain.com/api/dev/tasks?type=agent&toolbox=my-toolbox' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "tasks": [
    {
      "taskId": "123",
      "timestamp": 1672531200000,
      "title": "蛋白质结构分析",
      "toolbox": "protein-analyzer",
      "version": "1.0.0",
      "createdAt": "2025-01-01T00:00:00Z",
      "updatedAt": "2025-01-01T00:05:00Z",
      "isThinking": false,
      "debug": true
    }
  ]
}
响应字段说明
字段
类型
说明
taskId
string
任务 ID
timestamp
number
时间戳（毫秒）
title
string
任务标题
toolbox
string
工具箱名称
version
string
工具箱版本
createdAt
string
创建时间（ISO 8601）
updatedAt
string
更新时间（ISO 8601）
isThinking
boolean
是否正在执行中
debug
boolean
是否为调试任务

---
1.2 获取调试任务详情
获取指定调试任务的详细信息，包括消息列表和执行步骤。
请求
GET /api/dev/task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
Query 参数
参数
类型
必填
说明
limit
integer
否
返回的消息数量限制
curl 示例
curl -X GET 'https://your-domain.com/api/dev/task/123?limit=50' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "isThinking": false,
  "status": 2,
  "version": "1.0.0",
  "debug": true,
  "toolbox": {
    "name": "protein-analyzer",
    "description": "蛋白质结构分析工具",
    "long_description": "支持 PDB 文件解析、结构可视化...",
    "icon": "https://example.com/icon.png",
    "tags": ["biology", "protein"],
    "initial_assistant_message": "请上传您要分析的 PDB 文件",
    "input_schema": {},
    "demos": []
  },
  "messages": [
    {
      "id": "msg_001",
      "role": "user",
      "content": "分析 1ABC 蛋白质",
      "files": [],
      "created_at": "2025-01-01T00:00:00Z",
      "pipeline_id": 1
    },
    {
      "id": "msg_002",
      "role": "assistant",
      "content": "好的，我来帮您分析这个蛋白质结构...",
      "files": [],
      "created_at": "2025-01-01T00:00:05Z",
      "pipeline_id": 1
    }
  ],
  "steps": [
    {
      "id": "step_001",
      "status": "FINISHED",
      "tool_name": "pdb_parser",
      "display_name": "PDB 解析器",
      "pipeline_id": 1,
      "tool_data": {},
      "args": {"pdb_id": "1ABC"},
      "stdout": "Successfully parsed PDB file",
      "stderr": "",
      "created_at": "2025-01-01T00:00:01Z",
      "started_at": "2025-01-01T00:00:02Z",
      "ended_at": "2025-01-01T00:00:04Z"
    }
  ]
}
响应字段说明
字段
类型
说明
isThinking
boolean
任务是否正在执行
status
integer
任务状态码
version
string
工具箱版本
debug
boolean
是否为调试任务
toolbox
object
工具箱信息
toolbox.name
string
工具箱名称
toolbox.description
string
工具箱描述
toolbox.icon
string
工具箱图标 URL
toolbox.tags
array
工具箱标签列表
messages
array
消息列表
messages[].id
string
消息 ID
messages[].role
string
角色：user/assistant/tool
messages[].content
string
消息内容
messages[].files
array
关联的文件列表
steps
array
执行步骤列表
steps[].id
string
步骤 ID
steps[].status
string
状态：PENDING/RUNNING/FINISHED/FAILED
steps[].tool_name
string
工具名称
steps[].args
object
工具参数
steps[].stdout
string
标准输出
steps[].stderr
string
错误输出

---
1.3 创建调试任务
创建一个新的调试任务并发送第一条消息。
请求
POST /api/dev/message
请求体
参数
类型
必填
说明
message
string
是
消息内容
toolbox
string
是
工具箱名称
version
string
否
工具箱版本，默认使用最新版本
fileIds
array
否
关联的文件 ID 列表
curl 示例
curl -X POST 'https://your-domain.com/api/dev/message' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "请帮我分析这个蛋白质结构",
    "toolbox": "protein-analyzer",
    "version": "1.0.0",
    "fileIds": ["file_abc123"]
  }'
响应示例
{
  "success": true,
  "taskId": 123,
  "toolbox": "protein-analyzer",
  "version": "1.0.0",
  "debug": true
}
响应字段说明
字段
类型
说明
success
boolean
是否成功
taskId
integer
新创建的任务 ID
toolbox
string
工具箱名称
version
string
工具箱版本
debug
boolean
是否为调试任务

---
1.4 向调试任务发送消息
向已存在的调试任务发送新消息。
请求
POST /api/dev/task/{task_id}/message
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
请求体
参数
类型
必填
说明
message
string
是
消息内容
fileIds
array
否
关联的文件 ID 列表
curl 示例
curl -X POST 'https://your-domain.com/api/dev/task/123/message' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "继续分析活性位点",
    "fileIds": []
  }'
响应示例
{
  "success": true
}

---
1.5 停止调试任务
停止正在执行的调试任务。
请求
POST /api/dev/task/{task_id}/stop
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X POST 'https://your-domain.com/api/dev/task/123/stop' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true
}

---
1.6 删除调试任务
删除指定的调试任务。
请求
DELETE /api/dev/task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/dev/task/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true
}

---
1.7 提交 Kit 调试任务
提交一个 Kit 类型的调试任务，直接调用指定工具。
请求
POST /api/dev/kit/submit
请求体
参数
类型
必填
说明
toolbox
string
是
工具箱名称
tool
string
是
工具名称
input
object
是
工具输入参数
version
string
否
工具箱版本
curl 示例
curl -X POST 'https://your-domain.com/api/dev/kit/submit' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "toolbox": "protein-tools",
    "tool": "pdb_parser",
    "input": {
      "pdb_id": "1ABC",
      "chain": "A"
    },
    "version": "1.0.0"
  }'
响应示例
{
  "success": true,
  "task_id": 123,
  "step_id": 456,
  "message": "任务创建成功"
}
响应字段说明
字段
类型
说明
success
boolean
是否成功
task_id
integer
任务 ID
step_id
integer
步骤 ID，可用于查询执行状态
message
string
提示信息

---
2. 应用管理
2.1 获取应用列表
获取当前开发者创建的应用列表。
请求
GET /api/dev/apps
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 10，最大 50
status
string
否
状态筛选：draft/pending_review/published/offline
keyword
string
否
关键词搜索（匹配名称和描述）
curl 示例
curl -X GET 'https://your-domain.com/api/dev/apps?page=1&per_page=10&status=published' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Query successful",
  "data": {
    "items": [
      {
        "id": 123,
        "name": "protein-analyzer",
        "display_name": "蛋白质分析器",
        "description": "专业的蛋白质结构分析工具",
        "long_description": "支持 PDB 文件解析、结构可视化、活性位点预测...",
        "icon": "https://example.com/icons/protein.png",
        "tags": ["biology", "protein", "structure"],
        "type": "agent",
        "status": "published",
        "user_id": 456,
        "version": "1.2.0",
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-15T10:30:00Z"
      }
    ],
    "total": 25,
    "page": 1,
    "per_page": 10
  }
}
响应字段说明
字段
类型
说明
items
array
应用列表
items[].id
integer
应用 ID
items[].name
string
应用唯一标识（英文）
items[].display_name
string
应用显示名称
items[].description
string
简短描述
items[].long_description
string
详细描述
items[].icon
string
图标 URL
items[].tags
array
标签列表
items[].type
string
应用类型
items[].status
string
状态：draft/pending_review/published/offline
items[].version
string
当前版本
total
integer
总数量
page
integer
当前页码
per_page
integer
每页数量

---
2.2 获取应用详情
获取指定应用的详细信息。
请求
GET /api/dev/apps/{app_id}
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/apps/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Query successful",
  "data": {
    "id": 123,
    "name": "protein-analyzer",
    "display_name": "蛋白质分析器",
    "description": "专业的蛋白质结构分析工具",
    "long_description": "支持 PDB 文件解析、结构可视化...",
    "icon": "https://example.com/icons/protein.png",
    "tags": ["biology", "protein"],
    "type": "agent",
    "author": {
      "name": "张三"
    },
    "sifs": ["protein-sif-v1"],
    "knowledge_bases": ["protein-kb-001"],
    "need_license": true,
    "license_fee": 9900,
    "license_type": "monthly",
    "free_trials": 3,
    "status": "published",
    "version": "1.2.0",
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-15T10:30:00Z"
  }
}
响应字段说明
字段
类型
说明
sifs
array
关联的 SIF 镜像名称列表
knowledge_bases
array
关联的知识库 code 列表
need_license
boolean
是否需要授权
license_fee
integer
授权费用（分）
license_type
string
授权类型：monthly/yearly/permanent
free_trials
integer
免费试用次数

---
2.3 创建应用
创建一个新的应用。
请求
POST /api/dev/apps
请求体
参数
类型
必填
说明
name
string
是
应用唯一标识，只能包含小写字母、数字和连字符
display_name
string
是
应用显示名称
description
string
是
简短描述（建议 100 字以内）
long_description
string
否
详细描述
icon
string
否
图标 URL
tags
array
否
标签列表
type
string
否
应用类型，默认 agent
author
object
否
作者信息
author.name
string
否
作者名称
sifs
array
否
关联的 SIF 镜像名称列表
knowledge_bases
array
否
关联的知识库 code 列表
need_license
boolean
否
是否需要授权，默认 false
license_fee
integer
否
授权费用（分）
license_type
string
否
授权类型：monthly/yearly/permanent
free_trials
integer
否
免费试用次数，默认 0
curl 示例
curl -X POST 'https://your-domain.com/api/dev/apps' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "my-protein-app",
    "display_name": "我的蛋白质应用",
    "description": "这是一个示例应用",
    "long_description": "详细描述...",
    "type": "agent",
    "tags": ["biology", "protein"],
    "sifs": ["my-sif-v1"],
    "knowledge_bases": ["kb001"],
    "need_license": false
  }'
响应示例
{
  "code": 0,
  "message": "Application created successfully",
  "data": {
    "id": 124,
    "name": "my-protein-app",
    "display_name": "我的蛋白质应用",
    "status": "draft",
    "version": "1.0.0",
    "created_at": "2025-01-20T14:30:00Z"
  }
}

---
2.4 更新应用
更新指定应用的信息。
请求
PUT /api/dev/apps/{app_id}
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
请求体
参数
类型
必填
说明
display_name
string
否
应用显示名称
description
string
否
简短描述
long_description
string
否
详细描述
icon
string
否
图标 URL
tags
array
否
标签列表
author
object
否
作者信息
sifs
array
否
关联的 SIF 镜像
knowledge_bases
array
否
关联的知识库
need_license
boolean
否
是否需要授权
license_fee
integer
否
授权费用（分）
license_type
string
否
授权类型
free_trials
integer
否
免费试用次数
version
string
否
版本号
curl 示例
curl -X PUT 'https://your-domain.com/api/dev/apps/123' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "display_name": "更新后的名称",
    "description": "更新后的描述",
    "version": "1.1.0"
  }'
响应示例
{
  "code": 0,
  "message": "Application updated successfully",
  "data": {
    "id": 123,
    "name": "my-protein-app",
    "display_name": "更新后的名称",
    "version": "1.1.0",
    "updated_at": "2025-01-20T15:00:00Z"
  }
}

---
2.5 删除应用
删除指定的应用。只能删除 draft 状态的应用。
请求
DELETE /api/dev/apps/{app_id}
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/dev/apps/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Application deleted successfully"
}
错误响应
{
  "code": 400,
  "message": "只能删除草稿状态的应用"
}

---
2.6 提交应用审核
将应用提交审核，审核通过后可发布。
请求
POST /api/dev/apps/{app_id}/submit-review
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
请求体
参数
类型
必填
说明
version
string
是
要提交审核的工具箱版本
curl 示例
curl -X POST 'https://your-domain.com/api/dev/apps/123/submit-review' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "version": "1.0.0"
  }'
响应示例
{
  "code": 0,
  "message": "Submitted for review",
  "data": {
    "id": 123,
    "status": "pending_review",
    "version": "1.0.0"
  }
}

---
2.7 更新应用状态（下架/撤回）
下架已发布的应用或撤回审核中的应用。
请求
PUT /api/dev/apps/{app_id}/status
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
请求体
参数
类型
必填
说明
action
string
是
操作类型：offline（下架）或 withdraw（撤回审核）
comment
string
否
操作说明
curl 示例
curl -X PUT 'https://your-domain.com/api/dev/apps/123/status' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "action": "offline",
    "comment": "暂时下架进行维护"
  }'
响应示例
{
  "code": 0,
  "message": "Application taken down",
  "data": {
    "id": 123,
    "status": "offline"
  }
}

---
2.8 获取应用关联的工具箱列表
根据应用名称获取关联的所有工具箱版本。
请求
GET /api/dev/apps/{app_name}/toolboxes
路径参数
参数
类型
必填
说明
app_name
string
是
应用名称（唯一标识）
curl 示例
curl -X GET 'https://your-domain.com/api/dev/apps/my-app/toolboxes' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Query successful",
  "data": {
    "app_name": "my-app",
    "total": 3,
    "toolboxes": [
      {
        "id": 1,
        "name": "my-app",
        "version": "1.0.0",
        "path": "tools/my-app/1.0.0",
        "visible": true,
        "created_at": "2025-01-01T00:00:00Z"
      },
      {
        "id": 2,
        "name": "my-app",
        "version": "1.1.0",
        "path": "tools/my-app/1.1.0",
        "visible": true,
        "created_at": "2025-01-10T00:00:00Z"
      }
    ]
  }
}

---
2.9 提取应用收入到余额
将应用收入提取到用户账户余额。
请求
POST /api/dev/apps/income/withdraw-to-balance
请求体
参数
类型
必填
说明
amount
integer
是
提取金额（分）
curl 示例
curl -X POST 'https://your-domain.com/api/dev/apps/income/withdraw-to-balance' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "amount": 10000
  }'
响应示例
{
  "code": 0,
  "message": "Withdrawal successful",
  "data": {
    "withdrawn_amount": 10000,
    "new_app_income": 50000,
    "new_balance": 60000
  }
}
响应字段说明
字段
类型
说明
withdrawn_amount
integer
本次提取金额（分）
new_app_income
integer
提取后的应用收入余额（分）
new_balance
integer
提取后的用户余额（分）

---
3. 应用授权
3.1 授权应用给用户/团队
手动授权应用给指定用户或团队。
请求
POST /api/dev/apps/{app_id}/authorize
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
请求体
参数
类型
必填
说明
authorize_type
string
是
授权类型：user 或 workspace
authorize_id
integer
是
用户 ID 或团队 ID
expires_at
string
否
过期时间（ISO 8601 格式），不填则永不过期
remarks
string
否
备注
curl 示例
curl -X POST 'https://your-domain.com/api/dev/apps/123/authorize' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "authorize_type": "user",
    "authorize_id": 456,
    "expires_at": "2026-01-01T00:00:00Z",
    "remarks": "内部测试授权"
  }'
响应示例
{
  "code": 0,
  "message": "Authorization successful",
  "data": {
    "authorization_id": 789,
    "app_id": 123,
    "app_name": "my-app",
    "authorize_type": "user",
    "authorize_id": 456,
    "granted_by": "developer",
    "grant_type": "manual",
    "status": "active",
    "expires_at": "2026-01-01T00:00:00Z",
    "created_at": "2025-01-20T14:30:00Z"
  }
}

---
3.2 查看应用授权记录
查看应用的所有授权记录。
请求
GET /api/dev/apps/{app_id}/authorizations
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 10，最大 50
grant_type
string
否
授权类型筛选：manual 或 purchase
status
string
否
状态筛选：active 或 expired
curl 示例
curl -X GET 'https://your-domain.com/api/dev/apps/123/authorizations?page=1&status=active' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Query successful",
  "data": {
    "items": [
      {
        "id": 789,
        "app_name": "my-app",
        "authorize_type": "user",
        "authorize_id": 456,
        "grant_type": "manual",
        "status": "active",
        "expires_at": "2026-01-01T00:00:00Z",
        "created_at": "2025-01-20T14:30:00Z"
      }
    ],
    "total": 15,
    "page": 1,
    "per_page": 10
  }
}

---
3.3 撤销授权
撤销手动授权的记录。
请求
DELETE /api/dev/apps/{app_id}/authorizations/{auth_id}/revoke
路径参数
参数
类型
必填
说明
app_id
integer
是
应用 ID
auth_id
integer
是
授权记录 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/dev/apps/123/authorizations/789/revoke' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Authorization revoked",
  "data": {
    "authorization_id": 789,
    "app_id": 123,
    "revoked_at": "2025-01-20T15:00:00Z"
  }
}

---
3.4 搜索用户（用于授权）
根据用户名、邮箱或手机号搜索用户，用于授权操作。
请求
GET /api/dev/users/search
Query 参数（至少提供一个）
参数
类型
必填
说明
username
string
否
用户名（精确匹配）
email
string
否
邮箱（精确匹配）
phone
string
否
手机号（精确匹配）
workspace_name
string
否
团队名称（精确匹配）
curl 示例
curl -X GET 'https://your-domain.com/api/dev/users/search?email=user@example.com' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "Query successful",
  "data": {
    "user": {
      "id": 456,
      "username": "john_doe",
      "nickname": "John",
      "email": "jo***@example.com",
      "phone": "130****5678",
      "googleId": "google_id_123"
    },
    "workspaces": [
      {
        "id": 1,
        "name": "John's Team",
        "created_at": "2025-01-01T00:00:00Z"
      }
    ]
  }
}
注意：出于隐私保护，邮箱和手机号会进行脱敏处理。

---
4. 工具箱管理
4.1 上传工具箱
上传新的工具箱 ZIP 包。
请求
POST /api/dev/toolbox/upload
请求体
Content-Type: multipart/form-data
参数
类型
必填
说明
file
file
是
工具箱 ZIP 文件
ZIP 包结构要求
toolbox-name/
├── toolbox.yaml      # 工具箱配置文件（必需）
├── tools/            # 工具目录
│   ├── tool1.py
│   └── tool2.py
└── requirements.txt  # Python 依赖（可选）
curl 示例
curl -X POST 'https://your-domain.com/api/dev/toolbox/upload' \
  -H 'Authorization: Bearer <your_token>' \
  -F 'file=@/path/to/toolbox.zip'
响应示例
{
  "success": true,
  "message": "工具箱 protein-analyzer 版本 1.0.0 上传成功",
  "toolbox": {
    "name": "protein-analyzer",
    "version": "1.0.0",
    "path": "tools/protein-analyzer/1.0.0"
  }
}

---
4.2 获取工具箱列表
获取当前开发者上传的所有工具箱。
请求
GET /api/dev/toolbox/list
curl 示例
curl -X GET 'https://your-domain.com/api/dev/toolbox/list' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "获取工具箱列表成功",
  "toolboxes": [
    {
      "name": "protein-analyzer",
      "version": "1.0.0",
      "path": "tools/protein-analyzer/1.0.0",
      "visible": true
    },
    {
      "name": "protein-analyzer",
      "version": "1.1.0",
      "path": "tools/protein-analyzer/1.1.0",
      "visible": true
    }
  ]
}

---
4.3 更新工具箱
更新工具箱的可见性等属性。
请求
POST /api/dev/toolbox/update
请求体
参数
类型
必填
说明
name
string
是
工具箱名称
version
string
是
工具箱版本
visible
boolean
否
是否可见
curl 示例
curl -X POST 'https://your-domain.com/api/dev/toolbox/update' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "protein-analyzer",
    "version": "1.0.0",
    "visible": false
  }'
响应示例
{
  "success": true,
  "message": "工具箱 protein-analyzer 版本 1.0.0 更新成功",
  "toolbox": {
    "name": "protein-analyzer",
    "version": "1.0.0",
    "visible": false
  }
}

---
4.4 删除工具箱
删除指定版本的工具箱。
请求
POST /api/dev/toolbox/delete
请求体
参数
类型
必填
说明
name
string
是
工具箱名称
version
string
是
工具箱版本
curl 示例
curl -X POST 'https://your-domain.com/api/dev/toolbox/delete' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "protein-analyzer",
    "version": "1.0.0"
  }'
响应示例
{
  "success": true,
  "message": "工具箱 protein-analyzer 版本 1.0.0 删除成功",
  "toolbox": {
    "name": "protein-analyzer",
    "version": "1.0.0",
    "message": "工具箱 protein-analyzer 版本 1.0.0 已删除"
  }
}

---
4.5 设置工具箱标签
为工具箱设置标签。
请求
POST /api/dev/toolbox/set-tags
请求体
参数
类型
必填
说明
name
string
是
工具箱名称
version
string
是
工具箱版本
tags
array
是
标签列表
curl 示例
curl -X POST 'https://your-domain.com/api/dev/toolbox/set-tags' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "protein-analyzer",
    "version": "1.0.0",
    "tags": ["biology", "protein", "structure"]
  }'
响应示例
{
  "success": true,
  "data": {
    "name": "protein-analyzer",
    "version": "1.0.0",
    "tags": ["biology", "protein", "structure"]
  }
}

---
4.6 下载工具箱
下载指定版本的工具箱 ZIP 包。
请求
GET /api/dev/toolbox/download
Query 参数
参数
类型
必填
说明
name
string
是
工具箱名称
version
string
是
工具箱版本
curl 示例
curl -X GET 'https://your-domain.com/api/dev/toolbox/download?name=protein-analyzer&version=1.0.0' \
  -H 'Authorization: Bearer <your_token>' \
  -o toolbox.zip
响应
成功时返回 ZIP 文件流。

---
5. 镜像/SIF 管理
5.1 创建镜像（从上传文件）
通过上传的 SIF 文件创建镜像配置。
请求
POST /api/dev/mirror/create
请求体
参数
类型
必填
说明
name
string
是
镜像名称
version
string
是
镜像版本
remark
string
否
镜像描述
file_id
string
是*
已上传的 SIF 文件 ID（与 docker_url 二选一）
curl 示例
curl -X POST 'https://your-domain.com/api/dev/mirror/create' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "my-sif",
    "version": "1.0.0",
    "remark": "我的 SIF 镜像",
    "file_id": "uploaded_file_id"
  }'
响应示例
{
  "success": true,
  "message": "镜像配置创建成功",
  "data": {
    "id": 1,
    "name": "my-sif",
    "version": "1.0.0",
    "status": "completed",
    "path": "/path/to/sif/my-sif_1.0.0.sif",
    "created_at": "2025-01-20T14:30:00Z"
  }
}

---
5.2 创建镜像（从 Docker 镜像）
从 Docker 镜像转换为 SIF 格式（异步操作）。
请求
POST /api/dev/mirror/create
请求体
参数
类型
必填
说明
name
string
是
镜像名称
version
string
是
镜像版本
remark
string
否
镜像描述
docker_url
string
是*
Docker 镜像地址（与 file_id 二选一）
docker_username
string
否
Docker 仓库用户名（私有仓库需要）
docker_password
string
否
Docker 仓库密码
curl 示例
curl -X POST 'https://your-domain.com/api/dev/mirror/create' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "python-env",
    "version": "3.10",
    "remark": "Python 3.10 运行环境",
    "docker_url": "python:3.10-slim"
  }'
响应示例
{
  "success": true,
  "message": "Docker镜像转换任务已启动",
  "data": {
    "id": 2,
    "name": "python-env",
    "version": "3.10",
    "status": "pending",
    "task_id": "async-task-uuid",
    "created_at": "2025-01-20T14:30:00Z"
  }
}
注意：Docker 镜像转换是异步操作，返回状态为 pending。可通过 task_id 查询转换进度。

---
5.3 获取镜像列表
获取当前开发者的所有镜像配置。
请求
GET /api/dev/mirror/list
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 15
name
string
否
按名称模糊搜索
version
string
否
按版本模糊搜索
curl 示例
curl -X GET 'https://your-domain.com/api/dev/mirror/list?page=1&per_page=15' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "镜像列表获取成功",
  "data": {
    "items": [
      {
        "id": 1,
        "name": "my-sif",
        "version": "1.0.0",
        "remark": "我的 SIF 镜像",
        "status": "completed",
        "progress": 100.0,
        "progress_message": "转换完成",
        "error_message": "",
        "source_type": "upload",
        "docker_image": null,
        "is_working": true,
        "cuda_version": "12.2",
        "bind_paths": ["/data"],
        "path": "/path/to/sif/my-sif_1.0.0.sif",
        "created_at": "2025-01-20T14:30:00Z"
      },
      {
        "id": 2,
        "name": "python-env",
        "version": "3.10",
        "remark": "Python 环境",
        "status": "running",
        "progress": 45.0,
        "progress_message": "正在转换...",
        "source_type": "docker",
        "docker_image": "python:3.10-slim",
        "task_id": "async-task-uuid",
        "created_at": "2025-01-20T15:00:00Z"
      }
    ],
    "total": 2,
    "page": 1,
    "per_page": 15
  }
}
响应字段说明
字段
类型
说明
status
string
状态：pending/running/completed/failed
progress
float
进度百分比（0-100）
source_type
string
来源类型：upload（上传）或 docker（Docker 转换）
is_working
boolean
是否可用
cuda_version
string
CUDA 版本
bind_paths
array
绑定路径列表
task_id
string
异步任务 ID（仅转换中的镜像）

---
5.4 获取镜像详情
获取指定镜像的详细信息。
请求
GET /api/dev/mirror/{mirror_id}
路径参数
参数
类型
必填
说明
mirror_id
integer
是
镜像 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/mirror/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "镜像详情获取成功",
  "data": {
    "id": 1,
    "name": "my-sif",
    "version": "1.0.0",
    "remark": "我的 SIF 镜像",
    "status": "completed",
    "source_type": "upload",
    "docker_image": null,
    "is_working": true,
    "cuda_version": "12.2",
    "bind_paths": ["/data", "/scratch"],
    "path": "/path/to/sif/my-sif_1.0.0.sif",
    "created_at": "2025-01-20T14:30:00Z",
    "async_task_id": null
  }
}

---
5.5 更新镜像
更新镜像配置信息。
请求
PUT /api/dev/mirror/{mirror_id}
路径参数
参数
类型
必填
说明
mirror_id
integer
是
镜像 ID
请求体
参数
类型
必填
说明
name
string
否
新名称
version
string
否
新版本
remark
string
否
新描述
is_working
boolean
否
是否可用
cuda_version
string
否
CUDA 版本
bind_paths
array
否
绑定路径列表
file_id
string
否
新的 SIF 文件 ID（覆盖原文件）
docker_url
string
否
新的 Docker 镜像（重新转换）
curl 示例
curl -X PUT 'https://your-domain.com/api/dev/mirror/123' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "remark": "更新后的描述",
    "cuda_version": "12.2",
    "bind_paths": ["/data", "/scratch", "/home"]
  }'
响应示例
{
  "success": true,
  "message": "镜像配置更新成功",
  "data": {
    "id": 123,
    "name": "my-sif",
    "version": "1.0.0",
    "remark": "更新后的描述",
    "cuda_version": "12.2",
    "bind_paths": ["/data", "/scratch", "/home"]
  }
}

---
5.6 删除镜像
删除指定的镜像配置及文件。
请求
DELETE /api/dev/mirror/{mirror_id}
路径参数
参数
类型
必填
说明
mirror_id
integer
是
镜像 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/dev/mirror/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "删除成功",
  "data": {
    "id": 123,
    "name": "my-sif",
    "message": "镜像已删除"
  }
}

---
5.7 运行镜像
在 SLURM 集群上运行镜像中的命令。
请求
POST /api/dev/mirror/run
请求体
参数
类型
必填
说明
mirror_name
string
是
镜像名称
version
string
否
镜像版本，默认 latest
command
string
是
要执行的命令
slurm_config
object
否
SLURM 配置
slurm_config.partition
string
否
分区名称，如 gpu_3090
slurm_config.gpus
integer
否
GPU 数量
slurm_config.cpus
integer
否
CPU 数量
slurm_config.mem
string
否
内存大小，如 16G
slurm_config.time
string
否
时间限制，如 02:00:00
curl 示例
curl -X POST 'https://your-domain.com/api/dev/mirror/run' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "mirror_name": "python-env",
    "version": "3.10",
    "command": "python /app/train.py --epochs 100",
    "slurm_config": {
      "partition": "gpu_3090",
      "gpus": 1,
      "cpus": 4,
      "mem": "16G",
      "time": "04:00:00"
    }
  }'
响应示例
{
  "success": true,
  "dev_record_id": 456,
  "status": "pending"
}
响应字段说明
字段
类型
说明
dev_record_id
integer
运行记录 ID，用于查询状态
status
string
初始状态：pending

---
5.8 获取运行状态
获取镜像运行作业的状态。
请求
GET /api/dev/mirror/run/status/{dev_record_id}
路径参数
参数
类型
必填
说明
dev_record_id
integer
是
运行记录 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/mirror/run/status/456' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "状态获取成功",
  "data": {
    "id": 456,
    "sif_name": "python-env",
    "sif_version": "3.10",
    "command": "python /app/train.py --epochs 100",
    "status": "running",
    "progress": 35.0,
    "stdout": "Epoch 35/100\nLoss: 0.234\n",
    "stderr": "",
    "slurm_job_id": 12345,
    "created_at": "2025-01-20T14:30:00Z",
    "started_at": "2025-01-20T14:35:00Z",
    "ended_at": null
  }
}
状态说明
状态
说明
pending
等待调度
running
正在运行
completed
运行完成
failed
运行失败

---
5.9 获取运行记录列表
获取所有镜像运行记录。
请求
GET /api/dev/mirror/run/list
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 50
mirror_name
string
否
按镜像名称筛选
mirror_version
string
否
按镜像版本筛选
curl 示例
curl -X GET 'https://your-domain.com/api/dev/mirror/run/list?page=1&per_page=20' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "获取成功",
  "data": {
    "items": [
      {
        "id": 456,
        "sif_name": "python-env",
        "sif_version": "3.10",
        "command": "python /app/train.py",
        "status": "completed",
        "progress": 100.0,
        "stdout": "Training completed successfully",
        "stderr": "",
        "created_at": "2025-01-20T14:30:00Z"
      }
    ],
    "total": 25,
    "page": 1,
    "per_page": 20
  }
}

---
6. 知识库管理
6.1 获取知识库列表
获取当前开发者的知识库列表。
请求
GET /api/dev/knowledge-bases/list
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 10，最大 100
search
string
否
搜索关键字（匹配 name 或 code）
curl 示例
curl -X GET 'https://your-domain.com/api/dev/knowledge-bases/list?page=1&search=protein' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "rag_databases": [
    {
      "id": 1,
      "code": "KB_PROTEIN_001",
      "name": "蛋白质结构知识库",
      "status": "ready",
      "created_at": "2025-01-15T10:00:00Z",
      "updated_at": "2025-01-15T10:05:00Z"
    }
  ],
  "page": 1,
  "per_page": 10,
  "total": 1
}
状态说明
状态
说明
processing
正在处理中
ready
可用
failed
处理失败

---
6.2 上传知识库
上传新的知识库文件。
请求
POST /api/dev/knowledge-bases/upload
请求体
Content-Type: multipart/form-data
参数
类型
必填
说明
file
file
是
知识库文件
name
string
是
知识库名称
code
string
是
知识库唯一标识（全局唯一）
支持的文件格式
- txt, pdf, doc, docx, md, json, csv
- 最大文件大小：50MB
curl 示例
curl -X POST 'https://your-domain.com/api/dev/knowledge-bases/upload' \
  -H 'Authorization: Bearer <your_token>' \
  -F 'file=@/path/to/knowledge.pdf' \
  -F 'name=蛋白质结构知识库' \
  -F 'code=KB_PROTEIN_001'
响应示例
{
  "success": true,
  "message": "上传进行中",
  "rag_database": {
    "id": 1,
    "code": "KB_PROTEIN_001",
    "name": "蛋白质结构知识库",
    "status": "processing",
    "created_at": "2025-01-20T14:30:00Z"
  }
}
注意：知识库上传后需要进行向量化处理，初始状态为 processing，处理完成后变为 ready。

---
6.3 更新知识库
更新知识库的名称或文件。
请求
POST /api/dev/knowledge-bases/update
请求体
Content-Type: multipart/form-data
参数
类型
必填
说明
id
integer
是
知识库 ID
name
string
否
新名称
file
file
否
新文件（会重新处理）
curl 示例
curl -X POST 'https://your-domain.com/api/dev/knowledge-bases/update' \
  -H 'Authorization: Bearer <your_token>' \
  -F 'id=123' \
  -F 'name=更新后的知识库名称' \
  -F 'file=@/path/to/new_file.pdf'
响应示例
{
  "code": 0,
  "message": "知识库更新成功",
  "knowledge_base": {
    "id": 123,
    "code": "KB_PROTEIN_001",
    "name": "更新后的知识库名称",
    "status": "processing"
  }
}

---
6.4 删除知识库
删除指定的知识库。
请求
POST /api/dev/knowledge-bases/delete
请求体
参数
类型
必填
说明
code
string
是
知识库 code
curl 示例
curl -X POST 'https://your-domain.com/api/dev/knowledge-bases/delete' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "code": "KB_PROTEIN_001"
  }'
响应示例
{
  "code": 0,
  "message": "知识库删除成功"
}

---
6.5 下载知识库
下载知识库的原始文件。
请求
GET /api/dev/knowledge-bases/download
Query 参数
参数
类型
必填
说明
code
string
是
知识库 code
curl 示例
curl -X GET 'https://your-domain.com/api/dev/knowledge-bases/download?code=KB_PROTEIN_001' \
  -H 'Authorization: Bearer <your_token>' \
  -o knowledge.pdf
响应
成功时返回原始文件。

---
7. 实名认证
7.1 提交实名认证
提交实名认证申请。
请求
POST /api/dev/identity
请求体
Content-Type: multipart/form-data
参数
类型
必填
说明
real_name
string
是
真实姓名
id_card_number
string
是
身份证号码（18 位）
id_card_front
file
是
身份证正面照片
id_card_back
file
是
身份证背面照片
文件要求
- 格式：PNG, JPG, JPEG
- 大小：最大 5MB
curl 示例
curl -X POST 'https://your-domain.com/api/dev/identity' \
  -H 'Authorization: Bearer <your_token>' \
  -F 'real_name=张三' \
  -F 'id_card_number=110101199003076598' \
  -F 'id_card_front=@/path/to/front.jpg' \
  -F 'id_card_back=@/path/to/back.jpg'
响应示例
{
  "code": 0,
  "message": "身份验证申请提交成功",
  "data": {
    "id": 1,
    "user_id": 123,
    "status": "pending",
    "created_at": "2025-01-20T14:30:00Z"
  }
}

---
7.2 查询认证状态
查询当前用户的实名认证状态。
请求
GET /api/dev/identity/status
curl 示例
curl -X GET 'https://your-domain.com/api/dev/identity/status' \
  -H 'Authorization: Bearer <your_token>'
响应示例（审核中）
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "id": 1,
    "user_id": 123,
    "real_name": "张三",
    "id_card_number": "110101********6598",
    "id_card_front_url": "https://...",
    "id_card_back_url": "https://...",
    "status": "pending",
    "created_at": "2025-01-20T14:30:00Z"
  }
}
响应示例（已通过）
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "id": 1,
    "user_id": 123,
    "real_name": "张三",
    "status": "approved",
    "created_at": "2025-01-20T14:30:00Z",
    "reviewed_at": "2025-01-20T16:00:00Z",
    "developer_token": "dev_token_xxxxxxxx"
  }
}
响应示例（已拒绝）
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "id": 1,
    "user_id": 123,
    "status": "rejected",
    "rejection_reason": "身份证照片不清晰，请重新上传",
    "created_at": "2025-01-20T14:30:00Z",
    "reviewed_at": "2025-01-20T16:00:00Z"
  }
}
状态说明
状态
说明
pending
审核中
approved
已通过
rejected
已拒绝

---
8. 任务统计
8.1 获取开发者任务列表
获取使用开发者应用的任务列表。
请求
GET /api/dev/tasks
Query 参数
参数
类型
必填
说明
page
integer
否
页码，默认 1
per_page
integer
否
每页数量，默认 20
status
string
否
任务状态筛选
app_name
string
否
应用名称筛选
curl 示例
curl -X GET 'https://your-domain.com/api/dev/tasks?page=1&per_page=20&app_name=my-app' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "total": 150,
    "page": 1,
    "per_page": 20,
    "items": [
      {
        "id": 123,
        "title": "蛋白质结构分析任务",
        "toolbox": "protein-analyzer",
        "status": "FINISHED",
        "created_at": "2025-01-20T10:00:00Z",
        "updated_at": "2025-01-20T10:15:00Z",
        "disk_used": 1024.5,
        "user": {
          "id": 456,
          "username": "user123",
          "nickname": "研究员小王",
          "email": "wa***@example.com"
        }
      }
    ]
  }
}

---
8.2 获取任务提示词
获取任务使用的提示词列表。
请求
GET /api/dev/prompts/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/prompts/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "prompts": [
      {
        "id": 1,
        "task_id": 123,
        "name": "system_prompt",
        "content": "你是一个专业的蛋白质结构分析助手...",
        "created_at": "2025-01-20T10:00:00Z"
      }
    ]
  }
}

---
8.3 获取任务步骤
获取任务的执行步骤列表。
请求
GET /api/dev/steps/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/steps/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "steps": [
      {
        "id": 1,
        "task_id": 123,
        "tool": "pdb_parser",
        "status": "FINISHED",
        "tool_data": {
          "input": {"pdb_id": "1ABC"},
          "output": {"chains": ["A", "B"]}
        },
        "args": {"pdb_id": "1ABC"},
        "created_at": "2025-01-20T10:00:00Z",
        "started_at": "2025-01-20T10:00:01Z",
        "ended_at": "2025-01-20T10:00:05Z"
      }
    ]
  }
}

---
8.4 获取统计信息
获取开发者应用的使用统计信息。
请求
GET /api/dev/statistics
Query 参数
参数
类型
必填
说明
days
integer
否
统计天数，默认 30
curl 示例
curl -X GET 'https://your-domain.com/api/dev/statistics?days=30' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "code": 0,
  "message": "查询成功",
  "data": {
    "period_days": 30,
    "tasks": {
      "total": 1500,
      "recent": 320,
      "active": 15
    },
    "app_stats": [
      {
        "app_name": "protein-analyzer",
        "count": 800
      },
      {
        "app_name": "molecule-viewer",
        "count": 500
      }
    ]
  }
}
响应字段说明
字段
类型
说明
tasks.total
integer
总任务数
tasks.recent
integer
最近 N 天内的任务数
tasks.active
integer
正在执行的任务数
app_stats
array
各应用的任务数统计

---
9. 异步任务
9.1 获取异步任务状态
获取异步任务（如 Docker 镜像转换）的状态。
请求
GET /api/dev/async-task/{task_id}
路径参数
参数
类型
必填
说明
task_id
string
是
异步任务 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/async-task/task-uuid-123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "data": {
    "id": 1,
    "task_id": "task-uuid-123",
    "user_id": 456,
    "status": "running",
    "progress": 65.0,
    "progress_message": "正在构建镜像层 3/5...",
    "error_message": "",
    "result": null,
    "log_file_path": "/logs/task-uuid-123.log",
    "created_at": "2025-01-20T14:30:00Z",
    "completed_at": null
  }
}
响应字段说明
字段
类型
说明
status
string
状态：pending/running/completed/failed
progress
float
进度百分比（0-100）
progress_message
string
进度描述
error_message
string
错误信息（失败时）
result
object
任务结果（完成时）

---
9.2 获取异步任务日志
获取异步任务的详细日志。
请求
GET /api/dev/async-task/{task_id}/log
路径参数
参数
类型
必填
说明
task_id
string
是
异步任务 ID
curl 示例
curl -X GET 'https://your-domain.com/api/dev/async-task/task-uuid-123/log' \
  -H 'Authorization: Bearer <your_token>'
响应
返回 text/plain 格式的日志内容。

---
10. 普通任务 API
10.1 获取任务列表
获取当前用户的任务列表。
请求
GET /api/tasks
Query 参数
参数
类型
必填
说明
type
string
否
任务类型，默认 agent
workspace_id
integer
否
工作空间 ID
curl 示例
curl -X GET 'https://your-domain.com/api/tasks?type=agent&workspace_id=1' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "tasks": [
    {
      "taskId": "123",
      "timestamp": 1672531200000,
      "title": "蛋白质分析任务",
      "toolbox": "protein-analyzer",
      "toolboxIcon": "https://example.com/icon.png",
      "diskUsed": 1024.5,
      "createdAt": "2025-01-20T10:00:00Z",
      "updatedAt": "2025-01-20T10:15:00Z",
      "isThinking": false
    }
  ]
}

---
10.2 获取任务详情
获取指定任务的详细信息。
请求
GET /api/task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
Query 参数
参数
类型
必填
说明
limit
integer
否
消息数量限制
curl 示例
curl -X GET 'https://your-domain.com/api/task/123?limit=50' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "isThinking": false,
  "diskUsed": 1024.5,
  "toolbox": {
    "name": "protein-analyzer",
    "display_name": "蛋白质分析器",
    "version": "1.0.0",
    "description": "专业的蛋白质结构分析工具",
    "icon": "https://example.com/icon.png",
    "tags": ["biology"]
  },
  "messages": [
    {
      "id": "msg_001",
      "role": "user",
      "content": "分析 1ABC 蛋白质",
      "files": [],
      "created_at": "2025-01-20T10:00:00Z",
      "pipeline_id": 1
    }
  ],
  "steps": [
    {
      "id": "step_001",
      "status": "FINISHED",
      "tool_name": "pdb_parser",
      "display_name": "PDB 解析器",
      "pipeline_id": 1,
      "created_at": "2025-01-20T10:00:01Z",
      "started_at": "2025-01-20T10:00:02Z",
      "ended_at": "2025-01-20T10:00:05Z"
    }
  ]
}

---
10.3 获取任务状态
获取任务的执行状态。
请求
GET /api/task/status/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
Query 参数
参数
类型
必填
说明
step_id
integer
否
步骤 ID（获取特定步骤状态）
curl 示例
curl -X GET 'https://your-domain.com/api/task/status/123?step_id=456' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "is_thinking": true,
  "disk_used": 512.0,
  "job_status": "RUNNING",
  "job_submitted_at": "2025-01-20T10:00:00Z",
  "job_started_at": "2025-01-20T10:00:30Z",
  "partition": "gpu_3090",
  "queue_position": 0,
  "estimated_wait_time": 0
}

---
10.4 创建任务
创建新任务并发送第一条消息。
请求
POST /api/message
请求体
参数
类型
必填
说明
message
string
是
消息内容
toolbox
string
是
工具箱名称
fileIds
array
否
关联的文件 ID 列表
workspace_id
integer
否
工作空间 ID
curl 示例
curl -X POST 'https://your-domain.com/api/message' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "请分析这个蛋白质结构",
    "toolbox": "protein-analyzer",
    "fileIds": ["file_123"],
    "workspace_id": 1
  }'
响应示例
{
  "success": true,
  "taskId": "123"
}

---
10.5 向任务发送消息
向已存在的任务发送新消息。
请求
POST /api/message/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
请求体
参数
类型
必填
说明
message
string
是
消息内容
fileIds
array
否
关联的文件 ID 列表
curl 示例
curl -X POST 'https://your-domain.com/api/message/123' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "继续分析活性位点",
    "fileIds": []
  }'
响应示例
{
  "success": true
}

---
10.6 停止任务
停止正在执行的任务。
请求
POST /api/stop_task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X POST 'https://your-domain.com/api/stop_task/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "任务已停止"
}

---
10.7 删除任务
删除指定的任务（软删除）。
请求
DELETE /api/delete_task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/delete_task/123' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true,
  "message": "任务已删除"
}

---
10.8 重命名任务
修改任务的标题。
请求
POST /api/rename_task/{task_id}
路径参数
参数
类型
必填
说明
task_id
integer
是
任务 ID
请求体
参数
类型
必填
说明
name
string
是
新任务名称
workspace_id
integer
否
工作空间 ID
curl 示例
curl -X POST 'https://your-domain.com/api/rename_task/123' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "新任务名称"
  }'
响应示例
{
  "success": true,
  "message": "任务已重命名"
}

---
10.9 撤销消息
撤销指定的消息。
请求
DELETE /api/task/undo_message/{message_id}
路径参数
参数
类型
必填
说明
message_id
integer
是
消息 ID
curl 示例
curl -X DELETE 'https://your-domain.com/api/task/undo_message/456' \
  -H 'Authorization: Bearer <your_token>'
响应示例
{
  "success": true
}

---
10.10 提交 Kit 任务
提交一个 Kit 类型的任务。
请求
POST /api/task/kit/submit
请求体
参数
类型
必填
说明
toolbox
string
是
工具箱名称
input
object
是
输入参数（根据工具箱 input_schema）
workspace_id
integer
否
工作空间 ID
curl 示例
curl -X POST 'https://your-domain.com/api/task/kit/submit' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "toolbox": "pdb-analyzer",
    "input": {
      "pdb_id": "1ABC",
      "chain": "A",
      "analyze_type": "structure"
    },
    "workspace_id": 1
  }'
响应示例
{
  "success": true,
  "task_id": 123,
  "step_id": 456,
  "message": "任务创建成功"
}

---
11. 文件管理
11.1 上传文件
上传文件到服务器。
请求
POST /api/upload
请求体
Content-Type: multipart/form-data
参数
类型
必填
说明
file
file
是
要上传的文件
taskId
string
否
关联的任务 ID
curl 示例
curl -X POST 'https://your-domain.com/api/upload' \
  -H 'Authorization: Bearer <your_token>' \
  -F 'file=@/path/to/protein.pdb' \
  -F 'taskId=123'
响应示例
{
  "success": true,
  "file": {
    "id": "file_abc123",
    "type": "pdb",
    "name": "protein.pdb",
    "size": 102400
  },
  "taskId": "123"
}
响应字段说明
字段
类型
说明
file.id
string
文件 ID，用于后续引用
file.type
string
文件类型
file.name
string
文件名
file.size
integer
文件大小（字节）

---
11.2 下载文件
下载指定的文件。
请求
GET /api/file/download/{file_id}
路径参数
参数
类型
必填
说明
file_id
string
是
文件 ID
Query 参数
参数
类型
必填
说明
workspace_id
integer
否
工作空间 ID
curl 示例
curl -X GET 'https://your-domain.com/api/file/download/file_abc123' \
  -H 'Authorization: Bearer <your_token>' \
  -o downloaded_file.pdb
响应
成功时返回文件流。

---
11.3 批量下载文件
批量下载多个文件，返回 ZIP 压缩包。
请求
POST /api/file/download_multi
请求体
参数
类型
必填
说明
file_ids
array
是
文件 ID 列表
Query 参数
参数
类型
必填
说明
workspace_id
integer
否
工作空间 ID
task_id
integer
否
任务 ID
curl 示例
curl -X POST 'https://your-domain.com/api/file/download_multi' \
  -H 'Authorization: Bearer <your_token>' \
  -H 'Content-Type: application/json' \
  -d '{
    "file_ids": ["file_001", "file_002", "file_003"]
  }' \
  -o files.zip
响应
成功时返回 ZIP 文件流。

---
错误响应
通用错误格式
{
  "success": false,
  "message": "错误信息描述"
}
或
{
  "code": 400,
  "message": "错误信息描述"
}
HTTP 状态码说明
状态码
说明
200
请求成功
201
资源创建成功
202
异步请求已接受
400
请求参数错误
401
未授权（Token 无效或过期）
403
无权限访问
404
资源不存在
429
请求过于频繁
500
服务器内部错误
常见错误示例
Token 无效
{
  "success": false,
  "message": "Token is invalid or expired"
}
参数缺失
{
  "success": false,
  "message": "Missing required parameter: toolbox"
}
资源不存在
{
  "success": false,
  "message": "Task not found"
}
无权限
{
  "success": false,
  "message": "You don't have permission to access this resource"
}
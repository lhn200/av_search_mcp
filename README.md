# av_search_mcp

一个基于 **TMDB（The Movie Database）** 的 MCP 服务，支持**通过演员姓名查找其参演的电影**。

An MCP server that searches movies by actor/actress name, powered by the TMDB API.

> 仓库地址：https://github.com/lhn200/av_search_mcp

## 功能 / Tools

| 工具 | 说明 | 主要参数 |
|------|------|----------|
| `search_movies_by_actor` | 按演员姓名（中/英文）搜索其参演的电影，按上映时间倒序 | `actor_name`，`limit`（默认 10），`language`（默认 zh-CN） |
| `search_actor` | 按姓名搜索演员，返回候选人物及其 TMDB ID（用于重名消歧） | `actor_name` |
| `get_actor_movies` | 按 TMDB 人物 ID 列出其参演电影 | `person_id`，`limit`（默认 20） |
| `get_movie_details` | 按 TMDB 电影 ID 获取电影详情（评分、类型、时长、简介等） | `movie_id` |

示例提问：

- 「查一下周星驰演过哪些电影」
- 「Tom Hanks 最近上映的电影有哪些？」
- 「梁朝伟评分最高的电影是哪部？」

## 获取 TMDB API Key（免费）

1. 注册并登录 https://www.themoviedb.org/
2. 打开 https://www.themoviedb.org/settings/api 申请 API Key（个人用途免费）
3. 拿到 **API Key (v3)** 或 **Read Access Token (v4)** 均可，本服务自动识别

## 安装

```bash
git clone https://github.com/lhn200/av_search_mcp.git
cd av_search_mcp
pip install -r requirements.txt
```

要求 Python 3.10+。

## 运行

```bash
# Windows PowerShell
$env:TMDB_API_KEY = "你的APIKey"
python server.py

# Linux / macOS
export TMDB_API_KEY="你的APIKey"
python server.py
```

服务通过 stdio 传输运行，可直接接入 Claude Desktop、ChatMCP、Cursor 等 MCP 客户端。

## 客户端配置

```json
{
  "mcpServers": {
    "av-search": {
      "command": "python",
      "args": ["/absolute/path/to/av_search_mcp/server.py"],
      "env": {
        "TMDB_API_KEY": "<YOUR_TMDB_API_KEY>"
      }
    }
  }
}
```

## 项目结构

```
av_search_mcp/
├── server.py          # MCP 服务主体（FastMCP + TMDB API）
├── requirements.txt   # Python 依赖
├── chatmcp.yaml       # ChatMCP / mcp.so 平台配置
├── README.md          # 本文件
└── LICENSE            # MIT
```

## 技术栈

- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)（FastMCP）
- [httpx](https://www.python-httpx.org/) 异步 HTTP 客户端
- [TMDB API](https://developer.themoviedb.org/docs) 电影数据源

## License

MIT
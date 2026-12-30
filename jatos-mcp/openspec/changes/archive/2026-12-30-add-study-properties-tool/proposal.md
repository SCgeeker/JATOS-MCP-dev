# add-study-properties-tool — 唯讀查詢單一 study 與其 batch 的設定

## Why

發放受試任務前，研究者要核對線上 study 與 batch 的設定（回報網址、`studyInput`、`batchInput`、
人數上限、worker type 開關）是否與計畫一致。現有工具都讀不到這些值：

- `list_jatos_batches` 只回 id、title、active 與 worker type；
- `check_jatos_study_input`、`check_jatos_study_identity` 需要本機來源目錄；
- `export_jatos_study` 要下載整份 `.jzip`，為了幾個設定值太重。

缺口會把人推去用 `curl` 打會回傳整個帳號資料的清單端點，繞過本工具集的憑證與唯讀界線。

## What Changes

- 新增唯讀工具 `get_jatos_study_properties(url, token, study_uuid_or_id)`。
- 端點：`GET /jatos/api/v1/studies/:id/properties?withBatchProperties=true`
  （`modules/gui/conf/gui.routes`；`Api.getStudyProperties` 的 `id` 接受 ID 或 UUID）。
  只發這一次請求，不先取整個帳號的清單。
- 回傳欄位採**白名單**：API 回應含 `members`（帳號資料），不轉出。
- 伺服器沒給的欄位列進 `missing_fields`，不與「值為 null」混淆。

## 不做

- **不回傳 study link 代碼。** `GET /studies/:id/studyCodes` 在尚無 link 時會建立一筆
  （`StudyLinkService`），不是唯讀；唯讀的 `studyLinksData` 屬於 GUI 路由，不是 REST API。
- 不改 `list_jatos_batches` 的行為。

## Impact

- 規範：`mcp-interface` 新增一條 requirement。
- 程式：`server.py`、`README.md`；測試：新檔與 `test_registered_tools.py`。

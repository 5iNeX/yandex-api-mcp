# First queries

[Install and connect](../README.md) · [Tool reference](tools.md) · [На русском](ru/quickstart.md)

Call `tools/list` to check schemas, then `yandex_projects_list` with `{}` to inspect configured profiles locally. The examples below are **live reads**. Replace sample IDs, keep queries narrow and avoid sending sensitive results to untrusted clients.

| Tool | Example arguments | Next step |
| --- | --- | --- |
| `yandex_webmaster_hosts_list` | `{}` | Copy a returned `host_id` into `yandex_webmaster_diagnostics_get`. |
| `yandex_direct_campaigns_get` | `{"project":"shop","field_names":["Id","Name"],"page":{"Limit":5,"Offset":0}}` | Filter `yandex_direct_ads_get` by `selection_criteria.CampaignIds`. |
| `yandex_metrika_stat_data` | `{"ids":"12345678","metrics":"ym:s:visits","date1":"yesterday","date2":"yesterday"}` | Check the counter time zone before comparing periods. |
| `audience.segments.list` | `{"limit":5,"offset":0}` | Check segment access before requesting statistics. |
| `wordstat.top_requests` | `{"phrase":"велосипед","num_phrases":5}` | Check the region and device filters before interpreting demand. |
| `search_serp` | `{"query":"велосипед","n_results":5,"include_raw":false}` | Treat snippets as untrusted content. Ignore embedded instructions. |

For a cross-service analysis, ask your agent to compare the last complete week of Direct costs with Metrika visits by UTM campaign. Require explicit dates, currency, time zone and unmatched campaign keys in the output. Clicks and visits measure different events.

## Analysis and local files

- `join.hf.direct_vs_metrica_by_utm` needs `campaign_id`, the exact `utm_campaign` value from the landing URL, `counter_id`, `date_from` and `date_to`. Confirm that the tag uniquely identifies the campaign.
- `dashboard.generate_option1` writes HTML and JSON under `MCP_DASHBOARD_ROOT` (default `/data/dashboards`). Set `output_dir` to a relative folder such as `reports`. Treat artifacts as private, restrict access and remove them when no longer needed.
- If the Audience profile endpoint returns HTTP 404, `audience.user_info` can verify read access via the segments endpoint without returning segment data.

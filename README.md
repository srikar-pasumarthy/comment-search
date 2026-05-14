# comment-search

Find Unity Catalog tables that are missing descriptions.

A small Databricks notebook + job that scans every catalog the running
principal can see and lists tables (and views) whose `comment` is null
or empty. Useful for catalog-hygiene audits or as the first step in a
data-governance workflow.

## What it does

Queries `<catalog>.information_schema.tables` for every catalog reachable
from the workspace and surfaces rows where `comment` is null or
whitespace. Output is a single Spark `display()` table:

```
table_catalog | table_schema | table_name | table_type | table_owner | created | last_altered
```

## Requirements

- Databricks workspace with Unity Catalog
- Databricks CLI for asset-bundle deployment (`brew install databricks` or see https://docs.databricks.com/dev-tools/cli/install.html)
- A configured workspace profile:
  ```bash
  databricks auth login --host https://<your-workspace>.cloud.databricks.com --profile <profile>
  ```

## Deploy

From the repo root:

```bash
databricks bundle deploy --target dev --profile <profile>
```

This uploads `src/audit_missing_descriptions.py` to your workspace and
creates the job `[dev <you>] comment-search Audit Missing Descriptions`.

## Run

```bash
databricks bundle run audit_missing_descriptions --target dev --profile <profile>
```

Or trigger from the Databricks UI under **Workflows**.

## Parameters

| Name            | Default                                                              | Purpose                                                              |
|-----------------|----------------------------------------------------------------------|----------------------------------------------------------------------|
| `catalogs`      | (empty — all)                                                        | Comma-separated allow-list. Blank means every catalog you can see.   |
| `skip_catalogs` | `system,samples,__databricks_internal,hive_metastore,spark_catalog`  | Catalogs to ignore. Defaults skip non-UC / read-only catalogs.       |

## Notifications

The bundle wires `on_success` and `on_failure` email notifications to the
deploying user — Databricks delivers them natively, no SMTP credentials
required. Customize in `databricks.yml`.

## Project layout

```
.
├── README.md
├── databricks.yml          # asset-bundle definition (notebook + job)
└── src/
    └── audit_missing_descriptions.py
```

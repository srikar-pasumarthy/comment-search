# Databricks notebook source
# MAGIC %md
# MAGIC # Tables missing descriptions
# MAGIC
# MAGIC Lists every table (and view) across all Unity Catalog catalogs reachable
# MAGIC from this workspace whose `comment` is null or empty.

# COMMAND ----------

dbutils.widgets.text(
    "catalogs",
    "",
    "Catalogs allow-list (comma-separated, blank = all)",
)
dbutils.widgets.text(
    "skip_catalogs",
    "system,samples,__databricks_internal,hive_metastore,spark_catalog",
    "Catalogs to skip (comma-separated)",
)


def _csv(raw: str) -> list[str]:
    return [v.strip() for v in raw.split(",") if v.strip()]


allow = _csv(dbutils.widgets.get("catalogs"))
skip = set(_csv(dbutils.widgets.get("skip_catalogs")))

# COMMAND ----------

available = [r.catalog for r in spark.sql("SHOW CATALOGS").collect()]
catalogs = [c for c in available if (not allow or c in allow) and c not in skip]
print(f"Scanning {len(catalogs)} catalog(s): {catalogs}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Tables missing descriptions

# COMMAND ----------

from pyspark.sql import DataFrame


def _scan(catalog: str) -> DataFrame:
    return spark.sql(
        f"""
        SELECT
            table_catalog,
            table_schema,
            table_name,
            table_type,
            table_owner,
            created,
            last_altered
        FROM `{catalog}`.information_schema.tables
        WHERE (comment IS NULL OR trim(comment) = '')
          AND table_schema <> 'information_schema'
        """
    )


# Collect rows per catalog so we materialize once and surface per-catalog
# errors here rather than at display() time. Avoids .cache() because
# serverless compute doesn't support PERSIST TABLE.
batches, errors = [], []
for c in catalogs:
    try:
        df = _scan(c)
        batches.append((df.collect(), df.schema))
    except Exception as e:
        errors.append((c, str(e).splitlines()[0]))

if errors:
    print("Skipped (no access or no information_schema):")
    for c, msg in errors:
        print(f"  - {c}: {msg}")

if batches:
    rows = [r for batch_rows, _ in batches for r in batch_rows]
    schema = batches[0][1]
    if rows:
        missing = spark.createDataFrame(rows, schema).orderBy(
            "table_catalog", "table_schema", "table_name"
        )
        display(missing)
    else:
        print("All tables have descriptions.")
else:
    print("No catalogs scanned successfully.")

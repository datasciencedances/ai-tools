import pandas as pd
from pathlib import Path
import json
import yaml

with  open('config.yaml', 'r', encoding='utf-8') as file:
    config = yaml.safe_load(file)

DIR_NAME = Path(config["description_dir"])
SQL_DIR = DIR_NAME / "SQL"
OUTPUT_PATH = Path(config["output_path"])

table_joins = pd.ExcelFile(DIR_NAME / "tables_joins.xlsx")
table_df = table_joins.parse("tables")
join_df = table_joins.parse("joins")
other_tables = pd.ExcelFile(DIR_NAME / "other_descriptions.xlsx")
glossary_df = other_tables.parse("glossaries")
notes_df = other_tables.parse("notes")
examples_df = other_tables.parse("examples")

def parse_table_df(table_df):
    table_df.columns = ['table', 'columns','name', 'notes']
    table_groups = table_df.groupby("table")
    table_list = []
    for table, group in table_groups:
        table_dict = {"name": table}

        # fillna + làm sạch \xa0 + strip space
        clean_group = (
            group[["columns", "name", "notes"]]
            .fillna("")
            .map(lambda x: x.replace("\xa0", "").strip() if isinstance(x, str) else x)
        )

        table_dict["columns"] = clean_group.to_dict(orient="records")
        table_list.append(table_dict)
    return table_list

def parse_examples_df(examples_df, sql_dir):
    examples_id = examples_df["id"].tolist()

    example_sql_code = {}
    for example_id in examples_id:
        sql_file = sql_dir / f"{example_id}.sql"
        try:
            with open(sql_file, "r") as file:
                sql_code = file.read()
            example_sql_code[example_id] = sql_code
        except FileNotFoundError:
            example_sql_code[example_id] = None
    examples_df["sql_code"] = examples_df["id"].map(example_sql_code)
    examples_df.dropna(subset=["sql_code"], inplace=True)
    example_columns = ["id", "question", "question_alias_1", "question_alias_2", "question_alias_3", "sql_code"]
    return examples_df[example_columns].fillna("").to_dict(orient="records")

def parse_join_df(join_df):
    join_df.columns = ["table1", "table2", "table3", "join_condition"]
    return join_df.to_dict(orient="records")

def parse_glossary_df(glossary_df):
    return glossary_df.to_dict(orient="records")

results = {}
results["tables"] = parse_table_df(table_df)
results["joins"] = parse_join_df(join_df)
results["examples"] = parse_examples_df(examples_df, SQL_DIR)
with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(results, file, indent=4, ensure_ascii=False)
import pandas as pd
import json


def get_dataset_overview(df: pd.DataFrame):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    numerical_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string"]
    ).columns.tolist()

    datetime_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    overview = {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "column_names": df.columns.tolist(),
        "numerical_columns": numerical_columns,
        "categorical_columns": categorical_columns,
        "datetime_columns": datetime_columns,
        "data_types": df.dtypes.astype(str).to_dict(),
        "memory_usage_kb": round(
            df.memory_usage(deep=True).sum() / 1024, 2
        )
    }

    return overview

def get_descriptive_statistics(
    df: pd.DataFrame,
    column: str = None
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    numerical_df = df.select_dtypes(
        include="number"
    )

    if numerical_df.empty:
        raise ValueError(
            "No numerical columns found."
        )

    if column is not None:
        if column not in numerical_df.columns:
            raise ValueError(
                "Invalid numerical column."
            )

        numerical_df = numerical_df[[column]]

    statistics = numerical_df.describe().T

    statistics["median"] = numerical_df.median()
    statistics["sum"] = numerical_df.sum(min_count=1)

    statistics = statistics.round(2)

    return statistics.astype(object).where(
        pd.notna(statistics), None
    ).to_dict(orient="index")

def detect_missing_and_duplicates(df: pd.DataFrame):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    missing_values = df.isnull().sum()

    missing_percentage = (
        missing_values / len(df) * 100
    ).round(2)

    duplicate_count = int(df.duplicated().sum())

    result = {
        "total_rows": int(len(df)),
        "total_missing_values": int(
            missing_values.sum()
        ),
        "missing_values_by_column": (
            missing_values.to_dict()
        ),
        "missing_percentage_by_column": (
            missing_percentage.to_dict()
        ),
        "columns_with_missing_values": (
            missing_values[missing_values > 0]
            .index.tolist()
        ),
        "duplicate_rows": duplicate_count,
        "unique_rows": int(
            len(df) - duplicate_count
        ),
        "duplicate_percentage": round(
            duplicate_count / len(df) * 100, 2
        )
    }

    return result

def filter_dataset(
    df: pd.DataFrame,
    conditions: list,
    limit: int = 100
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if not isinstance(conditions, list) or not conditions:
        raise ValueError("Filter conditions are required.")

    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Limit must be between 1 and 1000.")

    filtered_df = df.copy()

    for condition in conditions:

        if not isinstance(condition, dict):
            raise ValueError("Invalid filter condition.")

        column = condition.get("column")
        operator = condition.get("operator")
        value = condition.get("value")

        if column not in filtered_df.columns:
            raise ValueError(f"Invalid column: {column}")

        series = filtered_df[column]

        if operator == "eq":
            mask = series == value

        elif operator == "ne":
            mask = series.notna() & (series != value)

        elif operator == "gt":
            mask = series > value

        elif operator == "lt":
            mask = series < value

        elif operator == "gte":
            mask = series >= value

        elif operator == "lte":
            mask = series <= value

        elif operator == "contains":
            mask = series.astype("string").str.contains(
                str(value),
                case=False,
                na=False,
                regex=False
            )

        elif operator == "in":
            if not isinstance(value, list):
                raise ValueError(
                    "IN operator requires a list."
                )

            mask = series.isin(value)

        elif operator == "isnull":
            mask = series.isnull()

        elif operator == "notnull":
            mask = series.notnull()

        else:
            raise ValueError(
                f"Unsupported operator: {operator}"
            )

        filtered_df = filtered_df[mask.fillna(False)]

    result_df = filtered_df.head(limit)

    return {
        "original_rows": int(len(df)),
        "filtered_rows": int(len(filtered_df)),
        "returned_rows": int(len(result_df)),
        "conditions": conditions,
        "data": json.loads(
            result_df.to_json(
                orient="records",
                date_format="iso"
            )
        )
    }

def aggregate_dataset(
    df: pd.DataFrame,
    group_by: list,
    aggregations: dict
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if not isinstance(group_by, list):
        raise ValueError("Group by must be a list.")

    if not isinstance(aggregations, dict) or not aggregations:
        raise ValueError("Aggregations are required.")

    supported_functions = {
        "sum", "mean", "count", "size",
        "min", "max", "median", "std", "nunique"
    }

    numeric_functions = {
        "sum", "mean", "median", "std"
    }

    for column in group_by:
        if column not in df.columns:
            raise ValueError(f"Invalid group column: {column}")

    aggregation_config = {}

    for column, functions in aggregations.items():

        if column not in df.columns:
            raise ValueError(f"Invalid column: {column}")

        if isinstance(functions, str):
            functions = [functions]

        if not isinstance(functions, list) or not functions:
            raise ValueError("Invalid aggregation functions.")

        for function in functions:

            if function not in supported_functions:
                raise ValueError(
                    f"Unsupported aggregation: {function}"
                )

            if function in numeric_functions:
                if not pd.api.types.is_numeric_dtype(df[column]):
                    raise ValueError(
                        f"{function} requires a numerical column."
                    )

            output_name = f"{column}_{function}"

            aggregation_config[output_name] = pd.NamedAgg(
                column=column,
                aggfunc=function
            )

    if group_by:

        result = df.groupby(
            group_by,
            dropna=False,
            observed=True
        ).agg(
            **aggregation_config
        ).reset_index()

    else:

        summary = {}

        for name, config in aggregation_config.items():

            summary[name] = df[config.column].agg(
                config.aggfunc
            )

        result = pd.DataFrame([summary])

    result = result.round(2)

    return {
        "original_rows": int(len(df)),
        "group_by": group_by,
        "aggregations": aggregations,
        "total_result_rows": int(len(result)),
        "returned_rows": int(min(len(result), 1000)),
        "data": json.loads(
            result.head(1000).to_json(
                orient="records",
                date_format="iso"
            )
        )
    }

def sort_dataset(
    df: pd.DataFrame,
    sort_by: list,
    ascending=True,
    limit: int = 100
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if not isinstance(sort_by, list) or not sort_by:
        raise ValueError("Sorting columns are required.")

    for column in sort_by:
        if column not in df.columns:
            raise ValueError(
                f"Invalid sorting column: {column}"
            )

    if isinstance(ascending, list):

        if len(ascending) != len(sort_by):
            raise ValueError(
                "Each sorting column requires a sorting order."
            )

        if not all(type(value) is bool for value in ascending):
            raise ValueError("Invalid sorting order.")

    elif type(ascending) is not bool:
        raise ValueError("Invalid sorting order.")

    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError(
            "Limit must be between 1 and 1000."
        )

    sorted_df = df.sort_values(
        by=sort_by,
        ascending=ascending,
        na_position="last"
    )

    result_df = sorted_df.head(limit)

    return {
        "original_rows": int(len(df)),
        "sort_by": sort_by,
        "ascending": ascending,
        "limit": limit,
        "returned_rows": int(len(result_df)),
        "data": json.loads(
            result_df.to_json(
                orient="records",
                date_format="iso"
            )
        )
    }

def analyze_correlation(
    df: pd.DataFrame,
    columns: list = None,
    method: str = "pearson"
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    supported_methods = {
        "pearson", "spearman", "kendall"
    }

    if method not in supported_methods:
        raise ValueError(
            "Unsupported correlation method."
        )

    numerical_df = df.select_dtypes(
        include="number"
    )

    if columns is not None:

        if not isinstance(columns, list) or not columns:
            raise ValueError("Columns must be a non-empty list.")

        if len(columns) != len(set(columns)):
            raise ValueError("Duplicate columns are not allowed.")

        for column in columns:
            if column not in numerical_df.columns:
                raise ValueError(
                    f"Invalid numerical column: {column}"
                )

        numerical_df = numerical_df[columns]

    if len(numerical_df.columns) < 2:
        raise ValueError(
            "At least two numerical columns are required."
        )

    correlation_matrix = numerical_df.corr(
        method=method,
        min_periods=2
    ).round(4)

    correlations = []

    column_names = numerical_df.columns.tolist()

    for i in range(len(column_names)):

        for j in range(i + 1, len(column_names)):

            column1 = column_names[i]
            column2 = column_names[j]

            value = correlation_matrix.loc[
                column1, column2
            ]

            if pd.isna(value):
                continue

            correlations.append({
                "column1": column1,
                "column2": column2,
                "correlation": float(value)
            })

    correlations.sort(
        key=lambda item: abs(item["correlation"]),
        reverse=True
    )

    return {
        "method": method,
        "numerical_columns": column_names,
        "correlation_matrix": json.loads(
            correlation_matrix.to_json()
        ),
        "correlations": correlations,
        "strongest_correlation": (
            correlations[0] if correlations else None
        )
    }

def assess_data_quality(df: pd.DataFrame):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    total_rows = len(df)
    total_columns = len(df.columns)
    total_cells = total_rows * total_columns

    missing_values = int(df.isnull().sum().sum())

    duplicate_rows = int(df.duplicated().sum())

    blank_values = 0
    blank_values_by_column = {}

    text_columns = df.select_dtypes(
        include=["object", "string", "category"]
    ).columns

    for column in text_columns:

        blank_count = int(
            df[column]
            .astype("string")
            .str.strip()
            .eq("")
            .fillna(False)
            .sum()
        )

        blank_values += blank_count

        if blank_count > 0:
            blank_values_by_column[column] = blank_count

    empty_columns = [
        column for column in df.columns
        if df[column].isnull().all()
    ]

    constant_columns = [
        column for column in df.columns
        if df[column].nunique(dropna=True) == 1
    ]

    completeness_score = (
        1 - (missing_values + blank_values) / total_cells
    ) * 100

    uniqueness_score = (
        1 - duplicate_rows / total_rows
    ) * 100

    quality_score = round(
        completeness_score * 0.6 +
        uniqueness_score * 0.4,
        2
    )

    if quality_score >= 95:
        quality_status = "Excellent"

    elif quality_score >= 80:
        quality_status = "Good"

    elif quality_score >= 60:
        quality_status = "Needs Improvement"

    else:
        quality_status = "Poor"

    recommendations = []

    if missing_values > 0:
        recommendations.append(
            "Review and handle missing values."
        )

    if duplicate_rows > 0:
        recommendations.append(
            "Review duplicate records before analysis."
        )

    if blank_values > 0:
        recommendations.append(
            "Review blank and whitespace-only values."
        )

    if empty_columns:
        recommendations.append(
            "Review completely empty columns."
        )

    if constant_columns:
        recommendations.append(
            "Review columns containing only one distinct value."
        )

    if not recommendations:
        recommendations.append(
            "No issues detected by the current quality checks."
        )

    return {
        "total_rows": int(total_rows),
        "total_columns": int(total_columns),
        "total_cells": int(total_cells),
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "blank_values": blank_values,
        "blank_values_by_column": blank_values_by_column,
        "empty_columns": empty_columns,
        "constant_columns": constant_columns,
        "completeness_score": round(
            completeness_score, 2
        ),
        "uniqueness_score": round(
            uniqueness_score, 2
        ),
        "quality_score": quality_score,
        "quality_status": quality_status,
        "recommendations": recommendations
    }
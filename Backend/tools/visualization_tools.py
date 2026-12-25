import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import io
import base64
import numpy as np


# Reusable Chart Encoding Function

def encode_chart(fig):

    buffer = io.BytesIO()

    try:
        fig.savefig(
            buffer,
            format="png",
            bbox_inches="tight",
            dpi=120
        )

        buffer.seek(0)

        encoded_image = base64.b64encode(
            buffer.read()
        ).decode("utf-8")

        return encoded_image

    finally:
        buffer.close()
        plt.close(fig)


# Dynamic Bar Chart

def generate_bar_chart(
    df: pd.DataFrame,
    x_column: str,
    y_column: str,
    title: str = None,
    orientation: str = "vertical"
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if x_column not in df.columns:
        raise ValueError("Invalid X-axis column.")

    if y_column not in df.columns:
        raise ValueError("Invalid Y-axis column.")

    if x_column == y_column:
        raise ValueError("Select different X and Y columns.")

    if not pd.api.types.is_numeric_dtype(df[y_column]):
        raise ValueError(
            "Y-axis column must be numerical."
        )

    if orientation not in ["vertical", "horizontal"]:
        raise ValueError("Invalid chart orientation.")

    chart_df = df[[x_column, y_column]].dropna()

    chart_df = chart_df[
        np.isfinite(chart_df[y_column])
    ]

    if chart_df.empty:
        raise ValueError("No valid data available.")

    if len(chart_df) > 50:
        raise ValueError(
            "Bar chart supports a maximum of 50 records."
        )

    labels = chart_df[x_column].astype(str)
    values = chart_df[y_column]

    positions = range(len(chart_df))

    fig, ax = plt.subplots(figsize=(10, 6))

    if orientation == "vertical":

        ax.bar(
            positions,
            values,
            color="steelblue"
        )

        ax.set_xticks(list(positions))

        ax.set_xticklabels(
            labels,
            rotation=45,
            ha="right"
        )

        ax.set_xlabel(x_column)
        ax.set_ylabel(y_column)

    else:

        ax.barh(
            positions,
            values,
            color="steelblue"
        )

        ax.set_yticks(list(positions))
        ax.set_yticklabels(labels)

        ax.set_xlabel(y_column)
        ax.set_ylabel(x_column)

        ax.invert_yaxis()

    ax.set_title(
        title or f"{y_column} by {x_column}"
    )

    fig.tight_layout()

    return {
        "chart_type": "bar",
        "orientation": orientation,
        "x_column": x_column,
        "y_column": y_column,
        "total_records": int(len(chart_df)),
        "image": encode_chart(fig)
    }

def generate_line_chart(
    df: pd.DataFrame,
    x_column: str,
    y_column: str,
    title: str = None,
    sort_x: bool = False,
    moving_average: int = None
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if x_column not in df.columns:
        raise ValueError("Invalid X-axis column.")

    if y_column not in df.columns:
        raise ValueError("Invalid Y-axis column.")

    if x_column == y_column:
        raise ValueError("Select different X and Y columns.")

    if not pd.api.types.is_numeric_dtype(df[y_column]):
        raise ValueError(
            "Y-axis column must be numerical."
        )

    chart_df = df[[x_column, y_column]].dropna().copy()

    chart_df = chart_df[
        np.isfinite(chart_df[y_column])
    ]

    if len(chart_df) < 2:
        raise ValueError(
            "At least two valid records are required."
        )

    if len(chart_df) > 1000:
        raise ValueError(
            "Line chart supports a maximum of 1000 records."
        )

    if sort_x:
        chart_df = chart_df.sort_values(
            by=x_column
        )

    if moving_average is not None:

        if (
            type(moving_average) is not int
            or moving_average < 2
            or moving_average > len(chart_df)
        ):
            raise ValueError(
                "Invalid moving average window."
            )

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        chart_df[x_column],
        chart_df[y_column],
        marker="o",
        color="steelblue",
        linewidth=2,
        label=y_column
    )

    if moving_average is not None:

        average_values = chart_df[y_column].rolling(
            window=moving_average
        ).mean()

        ax.plot(
            chart_df[x_column],
            average_values,
            color="orange",
            linestyle="--",
            linewidth=2,
            label=f"{moving_average}-period Moving Average"
        )

    ax.set_xlabel(x_column)
    ax.set_ylabel(y_column)

    ax.set_title(
        title or f"{y_column} Trend by {x_column}"
    )

    ax.tick_params(axis="x", labelrotation=45)

    ax.grid(True, alpha=0.3)

    ax.legend()

    fig.tight_layout()

    return {
        "chart_type": "line",
        "x_column": x_column,
        "y_column": y_column,
        "total_records": int(len(chart_df)),
        "moving_average": moving_average,
        "image": encode_chart(fig)
    }

def generate_pie_chart(
    df: pd.DataFrame,
    category_column: str,
    value_column: str,
    title: str = None,
    chart_type: str = "pie"
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if category_column not in df.columns:
        raise ValueError("Invalid category column.")

    if value_column not in df.columns:
        raise ValueError("Invalid value column.")

    if category_column == value_column:
        raise ValueError("Select different columns.")

    if not pd.api.types.is_numeric_dtype(
        df[value_column]
    ):
        raise ValueError(
            "Value column must be numerical."
        )

    if chart_type not in ["pie", "donut"]:
        raise ValueError("Invalid chart type.")

    chart_df = df[
        [category_column, value_column]
    ].dropna().copy()

    chart_df = chart_df[
        np.isfinite(chart_df[value_column])
    ]

    if chart_df.empty:
        raise ValueError("No valid data available.")

    if (chart_df[value_column] < 0).any():
        raise ValueError(
            "Negative values are not supported."
        )

    # Aggregate values by category

    chart_df = chart_df.groupby(
        category_column,
        as_index=False,
        observed=True
    )[value_column].sum()

    chart_df = chart_df[
        chart_df[value_column] > 0
    ]

    if chart_df.empty:
        raise ValueError(
            "Total value must be greater than zero."
        )

    if len(chart_df) > 15:
        raise ValueError(
            "Maximum 15 categories are supported."
        )

    labels = chart_df[category_column].astype(str)
    values = chart_df[value_column]

    total_value = float(values.sum())

    fig, ax = plt.subplots(figsize=(9, 7))

    wedge_properties = {
        "edgecolor": "white"
    }

    if chart_type == "donut":
        wedge_properties["width"] = 0.4

    ax.pie(
        values,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90,
        wedgeprops=wedge_properties
    )

    if chart_type == "donut":

        ax.text(
            0,
            0,
            f"Total\n{total_value:,.2f}",
            ha="center",
            va="center",
            fontsize=14,
            fontweight="bold"
        )

    ax.set_title(
        title or f"{value_column} by {category_column}"
    )

    ax.axis("equal")

    fig.tight_layout()

    percentages = {
        str(category): round(
            float(value) / total_value * 100, 2
        )
        for category, value in zip(labels, values)
    }

    return {
        "chart_type": chart_type,
        "category_column": category_column,
        "value_column": value_column,
        "total_categories": int(len(chart_df)),
        "total_value": total_value,
        "percentages": percentages,
        "image": encode_chart(fig)
    }

def generate_scatter_plot(
    df: pd.DataFrame,
    x_column: str,
    y_column: str,
    title: str = None,
    trend_line: bool = False
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if x_column not in df.columns:
        raise ValueError("Invalid X-axis column.")

    if y_column not in df.columns:
        raise ValueError("Invalid Y-axis column.")

    if x_column == y_column:
        raise ValueError("Select different columns.")

    for column in [x_column, y_column]:

        if not pd.api.types.is_numeric_dtype(df[column]):
            raise ValueError(
                f"{column} must be numerical."
            )

    chart_df = df[[x_column, y_column]].dropna().copy()

    chart_df = chart_df[
        np.isfinite(chart_df[x_column]) &
        np.isfinite(chart_df[y_column])
    ]

    if len(chart_df) < 2:
        raise ValueError(
            "At least two valid records are required."
        )

    if len(chart_df) > 10000:
        raise ValueError(
            "Maximum 10000 records are supported."
        )

    x_values = chart_df[x_column]
    y_values = chart_df[y_column]

    if trend_line and x_values.nunique() < 2:
        raise ValueError(
            "Trend line requires distinct X-axis values."
        )

    # Calculate correlation

    correlation = None

    if x_values.nunique() > 1 and y_values.nunique() > 1:

        correlation = x_values.corr(y_values)

        correlation = (
            round(float(correlation), 4)
            if np.isfinite(correlation)
            else None
        )

    # Generate scatter plot

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.scatter(
        x_values,
        y_values,
        color="steelblue",
        alpha=0.7,
        s=80,
        label="Data Points"
    )

    # Generate optional trend line

    if trend_line:

        slope, intercept = np.polyfit(
            x_values,
            y_values,
            1
        )

        line_x = np.linspace(
            x_values.min(),
            x_values.max(),
            100
        )

        line_y = slope * line_x + intercept

        ax.plot(
            line_x,
            line_y,
            color="red",
            linestyle="--",
            linewidth=2,
            label="Trend Line"
        )

    ax.set_xlabel(x_column)
    ax.set_ylabel(y_column)

    ax.set_title(
        title or f"{y_column} vs {x_column}"
    )

    ax.grid(True, alpha=0.3)

    ax.legend()

    fig.tight_layout()

    return {
        "chart_type": "scatter",
        "x_column": x_column,
        "y_column": y_column,
        "total_records": int(len(chart_df)),
        "correlation": correlation,
        "trend_line": trend_line,
        "image": encode_chart(fig)
    }

def generate_histogram(
    df: pd.DataFrame,
    column: str,
    bins: int = 10,
    title: str = None,
    show_mean: bool = False,
    show_median: bool = False
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if column not in df.columns:
        raise ValueError("Invalid column.")

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(
            "Column must be numerical."
        )

    if type(bins) is not int or not 1 <= bins <= 100:
        raise ValueError(
            "Bins must be between 1 and 100."
        )

    values = df[column].dropna()

    values = values[np.isfinite(values)]

    if values.empty:
        raise ValueError("No valid data available.")

    # Calculate statistics

    mean_value = float(values.mean())
    median_value = float(values.median())

    # Generate histogram

    fig, ax = plt.subplots(figsize=(10, 6))

    frequencies, bin_edges, patches = ax.hist(
        values,
        bins=bins,
        color="steelblue",
        edgecolor="white",
        alpha=0.8
    )

    # Optional mean line

    if show_mean:

        ax.axvline(
            mean_value,
            color="red",
            linestyle="--",
            linewidth=2,
            label=f"Mean: {mean_value:,.2f}"
        )

    # Optional median line

    if show_median:

        ax.axvline(
            median_value,
            color="green",
            linestyle=":",
            linewidth=2,
            label=f"Median: {median_value:,.2f}"
        )

    ax.set_xlabel(column)
    ax.set_ylabel("Frequency")

    ax.set_title(
        title or f"Distribution of {column}"
    )

    ax.grid(axis="y", alpha=0.3)

    if show_mean or show_median:
        ax.legend()

    fig.tight_layout()

    return {
        "chart_type": "histogram",
        "column": column,
        "bins": bins,
        "total_records": int(len(values)),
        "mean": round(mean_value, 2),
        "median": round(median_value, 2),
        "minimum": float(values.min()),
        "maximum": float(values.max()),
        "frequencies": frequencies.astype(int).tolist(),
        "bin_edges": bin_edges.tolist(),
        "image": encode_chart(fig)
    }

def generate_box_plot(
    df: pd.DataFrame,
    column: str,
    title: str = None,
    orientation: str = "vertical",
    show_mean: bool = False
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if column not in df.columns:
        raise ValueError("Invalid column.")

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(
            "Column must be numerical."
        )

    if orientation not in ["vertical", "horizontal"]:
        raise ValueError("Invalid orientation.")

    values = df[column].dropna()

    values = values[np.isfinite(values)]

    if len(values) < 4:
        raise ValueError(
            "At least four valid records are required."
        )

    # Calculate quartiles

    q1 = float(values.quantile(0.25))
    median = float(values.quantile(0.50))
    q3 = float(values.quantile(0.75))

    # Calculate Interquartile Range

    iqr = q3 - q1

    # Calculate outlier boundaries

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    # Identify outliers

    outliers = values[
        (values < lower_bound) |
        (values > upper_bound)
    ]

    # Calculate outlier percentage

    outlier_percentage = (
        len(outliers) / len(values)
    ) * 100

    # Generate Box Plot

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.boxplot(
        values,
        vert=(orientation == "vertical"),
        patch_artist=True,
        showmeans=show_mean,
        whis=1.5,
        boxprops={
            "facecolor": "lightblue",
            "edgecolor": "steelblue"
        },
        medianprops={
            "color": "red",
            "linewidth": 2
        },
        flierprops={
            "marker": "o",
            "markerfacecolor": "red",
            "markeredgecolor": "red",
            "markersize": 6
        }
    )

    if orientation == "vertical":

        ax.set_xticks([1])
        ax.set_xticklabels([column])
        ax.set_ylabel(column)
        ax.grid(axis="y", alpha=0.3)

    else:

        ax.set_yticks([1])
        ax.set_yticklabels([column])
        ax.set_xlabel(column)
        ax.grid(axis="x", alpha=0.3)

    ax.set_title(
        title or f"Box Plot of {column}"
    )

    fig.tight_layout()

    return {
        "chart_type": "box",
        "column": column,
        "orientation": orientation,
        "total_records": int(len(values)),
        "minimum": float(values.min()),
        "maximum": float(values.max()),
        "mean": round(float(values.mean()), 2),
        "q1": round(q1, 2),
        "median": round(median, 2),
        "q3": round(q3, 2),
        "iqr": round(iqr, 2),
        "lower_bound": round(lower_bound, 2),
        "upper_bound": round(upper_bound, 2),
        "outlier_count": int(len(outliers)),
        "outlier_percentage": round(
            outlier_percentage, 2
        ),
        "outliers": outliers.head(100).tolist(),
        "image": encode_chart(fig)
    }

def generate_correlation_heatmap(
    df: pd.DataFrame,
    columns: list = None,
    method: str = "pearson",
    title: str = None,
    annotate: bool = True
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if method not in ["pearson", "spearman", "kendall"]:
        raise ValueError(
            "Unsupported correlation method."
        )

    # Select numerical columns

    numerical_df = df.select_dtypes(
        include="number"
    ).copy()

    # Select specific columns if provided

    if columns is not None:

        if not isinstance(columns, list) or not columns:
            raise ValueError(
                "Columns must be a non-empty list."
            )

        if len(columns) != len(set(columns)):
            raise ValueError(
                "Duplicate columns are not allowed."
            )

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

    if len(numerical_df.columns) > 20:
        raise ValueError(
            "Maximum 20 numerical columns are supported."
        )

    # Handle infinite values

    numerical_df = numerical_df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    # Calculate correlation matrix

    correlation_matrix = numerical_df.corr(
        method=method,
        min_periods=2
    )

    column_names = correlation_matrix.columns.tolist()

    # Generate heatmap

    fig, ax = plt.subplots(figsize=(10, 8))

    color_map = plt.get_cmap("coolwarm").copy()

    color_map.set_bad(color="lightgray")

    heatmap = ax.imshow(
        correlation_matrix.to_numpy(dtype=float),
        cmap=color_map,
        vmin=-1,
        vmax=1
    )

    # Configure axis labels

    ax.set_xticks(range(len(column_names)))
    ax.set_yticks(range(len(column_names)))

    ax.set_xticklabels(
        column_names,
        rotation=45,
        ha="right"
    )

    ax.set_yticklabels(column_names)

    # Display correlation values

    if annotate:

        for i in range(len(column_names)):

            for j in range(len(column_names)):

                value = correlation_matrix.iloc[i, j]

                if pd.isna(value):

                    display_value = "N/A"
                    text_color = "black"

                else:

                    display_value = f"{value:.2f}"

                    text_color = (
                        "white"
                        if abs(value) > 0.7
                        else "black"
                    )

                ax.text(
                    j,
                    i,
                    display_value,
                    ha="center",
                    va="center",
                    color=text_color
                )

    # Add color scale

    colorbar = fig.colorbar(
        heatmap,
        ax=ax
    )

    colorbar.set_label("Correlation")

    ax.set_title(
        title or f"{method.title()} Correlation Heatmap"
    )

    fig.tight_layout()

    # Identify correlation pairs

    correlations = []

    for i in range(len(column_names)):

        for j in range(i + 1, len(column_names)):

            value = correlation_matrix.iloc[i, j]

            if pd.notna(value):

                correlations.append({
                    "column1": column_names[i],
                    "column2": column_names[j],
                    "correlation": round(float(value), 4)
                })

    correlations.sort(
        key=lambda item: abs(item["correlation"]),
        reverse=True
    )

    # Convert NaN values to None

    matrix = correlation_matrix.round(4).astype(object)

    matrix = matrix.where(
        pd.notna(matrix),
        None
    )

    return {
        "chart_type": "heatmap",
        "method": method,
        "numerical_columns": column_names,
        "total_columns": len(column_names),
        "correlation_matrix": matrix.to_dict(),
        "correlations": correlations,
        "strongest_correlation": (
            correlations[0]
            if correlations
            else None
        ),
        "image": encode_chart(fig)
    }

def recommend_charts(
    df: pd.DataFrame,
    max_recommendations: int = 10
):

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if (
        type(max_recommendations) is not int
        or not 1 <= max_recommendations <= 50
    ):
        raise ValueError(
            "Maximum recommendations must be between 1 and 50."
        )

    # Identify column types

    numerical_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "string", "bool"]
    ).columns.tolist()

    datetime_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    recommendations = []

    # 1. Bar Chart and Pie/Donut Chart

    for category in categorical_columns:

        unique_count = df[category].nunique()

        if not 2 <= unique_count <= 50:
            continue

        for numerical in numerical_columns:

            valid_data = df[
                [category, numerical]
            ].dropna()

            valid_data = valid_data[
                np.isfinite(valid_data[numerical])
            ]

            if valid_data.empty:
                continue

            recommendations.append({
                "chart_type": "bar",
                "x_column": category,
                "y_column": numerical,
                "aggregation_required": True,
                "suggested_aggregation": "sum",
                "reason": (
                    f"Compare {numerical} across "
                    f"{category} categories."
                )
            })

            if (
                unique_count <= 15
                and (valid_data[numerical] >= 0).all()
                and valid_data[numerical].sum() > 0
            ):

                recommendations.append({
                    "chart_type": "pie",
                    "category_column": category,
                    "value_column": numerical,
                    "alternative_chart": "donut",
                    "reason": (
                        f"Show percentage contribution "
                        f"of {numerical} by {category}."
                    )
                })

    # 2. Line Chart

    for date_column in datetime_columns:

        for numerical in numerical_columns:

            valid_data = df[
                [date_column, numerical]
            ].dropna()

            valid_data = valid_data[
                np.isfinite(valid_data[numerical])
            ]

            if 2 <= len(valid_data) <= 1000:

                recommendations.append({
                    "chart_type": "line",
                    "x_column": date_column,
                    "y_column": numerical,
                    "sort_x": True,
                    "reason": (
                        f"Analyze {numerical} trends "
                        f"over time."
                    )
                })

    # 3. Scatter Plot

    for i in range(len(numerical_columns)):

        for j in range(i + 1, len(numerical_columns)):

            x_column = numerical_columns[i]
            y_column = numerical_columns[j]

            valid_data = df[
                [x_column, y_column]
            ].dropna()

            valid_data = valid_data[
                np.isfinite(valid_data[x_column]) &
                np.isfinite(valid_data[y_column])
            ]

            if 2 <= len(valid_data) <= 10000:

                recommendations.append({
                    "chart_type": "scatter",
                    "x_column": x_column,
                    "y_column": y_column,
                    "reason": (
                        f"Analyze the relationship between "
                        f"{x_column} and {y_column}."
                    )
                })

    # 4. Histogram and Box Plot

    for numerical in numerical_columns:

        values = df[numerical].dropna()
        values = values[np.isfinite(values)]

        if len(values) >= 1:

            recommendations.append({
                "chart_type": "histogram",
                "column": numerical,
                "reason": (
                    f"Understand the distribution "
                    f"of {numerical}."
                )
            })

        if len(values) >= 4:

            recommendations.append({
                "chart_type": "box",
                "column": numerical,
                "reason": (
                    f"Identify potential outliers and "
                    f"quartiles in {numerical}."
                )
            })

    # 5. Correlation Heatmap

    if 2 <= len(numerical_columns) <= 20:

        recommendations.append({
            "chart_type": "heatmap",
            "columns": numerical_columns,
            "reason": (
                "Analyze relationships between "
                "multiple numerical columns."
            )
        })

    # Return recommendations

    return {
        "total_rows": int(len(df)),
        "total_columns": int(len(df.columns)),
        "numerical_columns": numerical_columns,
        "categorical_columns": categorical_columns,
        "datetime_columns": datetime_columns,
        "total_recommendations": len(recommendations),
        "returned_recommendations": min(
            len(recommendations),
            max_recommendations
        ),
        "recommendations": recommendations[
            :max_recommendations
        ]
    }
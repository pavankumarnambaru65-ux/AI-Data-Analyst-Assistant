import matplotlib.pyplot as plt
import io
import base64


def generate_chart(data, chart_type, dimension, measure, aggregation):

    plt.figure(figsize=(12, 7))

    # -----------------------------
    # Create meaningful labels
    # -----------------------------

    if aggregation == "count":
        title = f"Number of Vehicles by {dimension}"
        y_label = "Number of Vehicles"
    elif aggregation == "mean":
        title = f"Average {measure} by {dimension}"
        y_label = f"Average {measure}"
    elif aggregation == "sum":
        title = f"Total {measure} by {dimension}"
        y_label = f"Total {measure}"
    else:
        title = f"{measure} by {dimension}"
        y_label = measure

    # -----------------------------
    # Bar Chart
    # -----------------------------

    if chart_type == "bar":

        # Use horizontal bars when there are many categories
        if len(data) >= 10:

            bars = plt.barh(
                data[dimension].astype(str),
                data[measure]
            )

            plt.xlabel(y_label)
            plt.ylabel(dimension)
            plt.title(title)

            plt.gca().invert_yaxis()

            # Display values
            for bar in bars:
                value = bar.get_width()

                if aggregation == "count":
                    label = f"{int(value):,}"
                else:
                    label = f"{value:,.1f}"

                plt.text(
                    value,
                    bar.get_y() + bar.get_height() / 2,
                    f" {label}",
                    va="center"
                )

        else:

            bars = plt.bar(
                data[dimension].astype(str),
                data[measure]
            )

            plt.xlabel(dimension)
            plt.ylabel(y_label)
            plt.title(title)
            plt.xticks(rotation=45, ha="right")

            # Display values
            for bar in bars:
                value = bar.get_height()

                if aggregation == "count":
                    label = f"{int(value):,}"
                else:
                    label = f"{value:,.1f}"

                plt.text(
                    bar.get_x() + bar.get_width() / 2,
                    value,
                    label,
                    ha="center",
                    va="bottom"
                )

    # -----------------------------
    # Line Chart
    # -----------------------------

    elif chart_type == "line":

        plt.plot(
            data[dimension],
            data[measure],
            marker="o"
        )

        plt.xlabel(dimension)
        plt.ylabel(y_label)
        plt.title(title)

        # Display values
        for x, y in zip(data[dimension], data[measure]):

            if aggregation == "count":
                label = f"{int(y):,}"
            else:
                label = f"{y:,.1f}"

            plt.annotate(
                label,
                (x, y),
                textcoords="offset points",
                xytext=(0, 8),
                ha="center"
            )

    # -----------------------------
    # Pie Chart
    # -----------------------------

    elif chart_type == "pie":

        values = data[measure].tolist()

        def make_autopct(values):
            total = sum(values)

            def autopct(pct):
                value = pct * total / 100

                if aggregation == "count":
                    return f"{int(value):,}\n({pct:.1f}%)"

                return f"{value:,.1f}\n({pct:.1f}%)"

            return autopct

        plt.pie(
            values,
            labels=data[dimension].astype(str),
            autopct=make_autopct(values)
        )

        plt.title(title)

    else:
        raise ValueError(
            f"Unsupported chart type: {chart_type}"
        )

    plt.tight_layout()

    buffer = io.BytesIO()

    plt.savefig(
        buffer,
        format="png",
        dpi=120
    )

    plt.close()

    buffer.seek(0)

    return base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")
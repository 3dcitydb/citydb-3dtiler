# External
import sqlglot
from sqlglot import exp
# Internals
import argparse
import sys
import re
from validators.validate_cql2 import VALUE_COLUMN_BY_TYPE

SQL_COMPARISON_TYPES = (
    exp.EQ,   # =
    exp.NEQ,  # != or <>
    exp.GT,   # >
    exp.GTE,  # >=
    exp.LT,   # <
    exp.LTE,  # <=
)

def is_unquoted_number(node) -> bool:
    # Unwrap parentheses and unary signs so that values such as
    # -4, +4, and (4) are also recognized as numeric literals.
    if isinstance(node, (exp.Neg, exp.Pos, exp.Paren)):
        return is_unquoted_number(node.this)
    # Numeric SQL literals are unquoted.
    # String literals such as '4' have is_number=False.
    return isinstance(node, exp.Literal) and node.is_number

def has_unquoted_values(where_expr: str,dialect: str = "postgres",) -> bool:
    # Check the RHS of comparisons in a SQL WHERE condition.
    condition_tree = sqlglot.parse_one(
        where_expr,
        read=dialect,
    )
    # Inspect comparisons nested inside AND, OR, NOT, and others
    for comparison in condition_tree.find_all(*SQL_COMPARISON_TYPES):
        if is_unquoted_number(comparison.right):
            return True
    return False

def unquoted_number_text(node) -> str | None:
    """Return the text of an unquoted numeric literal, if present."""
    # Remove parentheses around a numeric literal.
    if isinstance(node, exp.Paren):
        return unquoted_number_text(node.this)
    # Preserve the sign of values such as -4.5 and +4.
    if isinstance(node, (exp.Neg, exp.Pos)):
        value = unquoted_number_text(node.this)
        if value is None:
            return None
        sign = "-" if isinstance(node, exp.Neg) else "+"
        return sign + value
    # Numeric SQL literals are unquoted by definition.
    # String literals such as '4' have is_number=False.
    if isinstance(node, exp.Literal) and node.is_number:
        return str(node.this)
    # Columns, strings, booleans, functions, parameters, and other
    # expressions are not unquoted numeric literals.
    return None

def quote_sql_values(where_expr: str,dialect: str = "postgres",) -> str:
    # Quote numeric literals on the RHS of SQL comparisons.
    tree = sqlglot.parse_one(where_expr, read=dialect)
    # Convert the tree to a list before modifying nodes during traversal.
    for comparison in list(tree.find_all(*SQL_COMPARISON_TYPES)):
        value = unquoted_number_text(comparison.right)
        if value is not None:
            # Replace the numeric literal with a string literal.
            # SQLGlot adds the single quotes when rendering the SQL.
            comparison.right.replace(
                exp.Literal.string(value)
            )
    return tree.sql(dialect=dialect)

def validate_sql(value):
    # Replace the wildcard "~geom" as gmdt.geometry
    wildcard_columns = {
        "~geom": "gmdt.geometry",
        "~class": "oc.classname",
        "~namespace": "ns.alias",
        "~lod": "pro_lod.val_lod"
    }
    new_value = value

    # Replace every existing wildcard in the query in the given order
    for wildcard, sql_column in wildcard_columns.items():
        new_value = new_value.replace(wildcard, sql_column)

    operators = [
        "=",
        ">",
        "<",
        "st_intersect",
        "st_intersects",
        "&&",
        "@",
        "st_contains",
        "st_dwithin",
        "like",
        "between"
    ]
    if not any(op in new_value.lower() for op in operators):
        raise argparse.ArgumentTypeError(
            f"Invalid SQL filter: '{value}'\n"
            "Did you forget to wrap the filter in quotes?\n"
            "Correct usage: --sql-filter \"\\\"bldg_usage\\\" = residential\""
        )
    if has_unquoted_values(new_value):
        new_value = quote_sql_values(new_value)
    return new_value


def append_pro_value_for_sql(where_expr: str, attributes_dict: dict, dialect: str = "postgres") -> str:
    tree = sqlglot.parse_one(where_expr, read=dialect)
    for column in list(tree.find_all(exp.Column)):
        if not isinstance(column.this, exp.Identifier):
             continue
        # Do not change the wildcards (~geom/gmdt.geometry)
        if column.table:
            continue
        attribute_name = column.name
        # Do not change the attribute name if it is not stored in attributes_dict.
        if attribute_name not in attributes_dict:
            continue
        value_column = VALUE_COLUMN_BY_TYPE[
            attributes_dict[attribute_name]
        ]
        replacement = exp.Column(
            this=exp.Identifier(
                this=value_column,
                quoted=False,
            ),
            table=column.this.copy(),
        )
        column.replace(replacement)
    return tree.sql(dialect=dialect)
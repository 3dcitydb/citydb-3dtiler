# External
import sqlglot
from sqlglot import exp
# Internals
import argparse
import sys
import re

SQL_COMPARISON_TYPES = (
    exp.EQ,   # =
    exp.NEQ,  # != or <>
    exp.GT,   # >
    exp.GTE,  # >=
    exp.LT,   # <
    exp.LTE,  # <=
)

# Cancelled former regex-based unquoted value finder
# def has_unquoted_values(expr: str) -> bool:
#     pattern = r"\b\w+\b\s*(=|!=|>=|<=|>|<)\s*('[^']*'|[^'\s]+)"
#     for match in re.finditer(pattern, expr):
#         value = match.group(2)
#         # if not properly quoted → it's invalid
#         if not (value.startswith("'") and value.endswith("'")):
#             return True
#     return False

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

# Cancelled the former Regex-based value quoter
# def quote_sql_values(expr: str) -> str:
#     # (\b\w+\b) : Column name
#     # (=|!=|>=|<=|>|<) : Comparisons Operators
#     # ('.*?'|\d+(?:\.\d+)?|\w+) : String, integer or floats
#     pattern = r"(\b\w+\b)\s*(=|!=|>=|<=|>|<)\s*('.*?'|\d+(?:\.\d+)?|\w+)"
#     def replacer(match):
#         field = match.group(1)
#         op = match.group(2)
#         value = match.group(3)
#         # already quoted → leave as-is
#         if value.startswith("'") and value.endswith("'"):
#             return match.group(0)
#         return f"{field} {op} '{value}'"
#     return re.sub(pattern, replacer, expr)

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
    # Check if the geometry referred as ~geom
    if value.find("~geom"):
        new_value = value.replace("~geom", "gmdt.geometry")
    # Check if it looks like a valid CQL2 expression
    # If it doesn't contain spaces or operators, it's probably missing quotes
    if not any(op in value for op in ['=', '>', '<', 'st_intersect', 'st_intersects', '&&', '@', 'st_contains', 'st_dwithin']):
        raise argparse.ArgumentTypeError(
            f"Invalid SQL filter: '{value}'\n"
            "Did you forget to wrap the filter in quotes?\n"
            "Correct usage: --sql-filter \"\\\"bldg_usage\\\" = residential\""
        )
    if has_unquoted_values(new_value):
        # print("has unquoted values!!!")
        return_val = quote_sql_values(new_value)
        print(return_val)
    else:
        # print("all values are quoted.")
        return_val = new_value

    return return_val

# Cancelled former regex-based pro_value adder
# def append_pro_value_for_sql(expr):
#     pattern = r"(\b\w+\b)(\s*(?:=|!=|>|<|>=|<=)\s*(?:'[^']*'|\S+))"
#     return re.sub(
#         pattern,
#         lambda m: f"{m.group(1)}.pro_value{m.group(2)}",
#         expr
#     )

def append_pro_value_for_sql(
    where_expr: str,
    dialect: str = "postgres",
) -> str:
    # Replace comparison columns with '<column_name>.pro_value'.
    tree = sqlglot.parse_one(where_expr, read=dialect)
    # Inspect all comparisons, including those nested inside AND/OR.
    for comparison in list(tree.find_all(*SQL_COMPARISON_TYPES)):
        column = comparison.left
        # Only transform a plain column reference on the LHS.
        # Arithmetic expressions, functions, and literals are left unchanged.
        if not isinstance(column, exp.Column):
            continue
        if not isinstance(column.this, exp.Identifier):
            continue
        # Leave already qualified columns such as schema.table.column
        # unchanged instead of adding another qualification level.
        if any(
            column.args.get(key) is not None
            for key in ("table", "db", "catalog")
        ):
            continue
        # Reuse the original identifier as the table qualification.
        # copy() preserves quoting and Unicode characters.
        replacement = exp.Column(
            this=exp.Identifier(
                this="pro_value",
                quoted=False,
            ),
            table=column.this.copy(),
        )
        column.replace(replacement)
    return tree.sql(dialect=dialect)
# Externals
from pygeofilter import ast, values
from pygeofilter.parsers.cql2_text import parse
from pygeoif import shape
# Internals
from datetime import date, datetime
import argparse
import sys
import re

# CANCELLED REGEX FUNCTION
# def has_unquoted_values(expr):
#     #pattern = r"\b\w+\b\s*(=|!=|>|<|>=|<=)\s*([^ ]+)"
#     pattern = r"\b\w+\b\s*(=|!=|>|<|>=|<=)\s*([^ ]+)"
#     for match in re.finditer(pattern, expr):
#         value = match.group(2).strip()
#         # If it doesn't start and end with single quotes, it's unquoted
#         if not (value.startswith("'") and value.endswith("'")):
#             return True

#     return False

def has_unquoted_values(expr):
    tree = parse(expr)
    def inspect(node):
        if not isinstance(node, ast.Node):
            return False
        if isinstance(node, ast.Comparison):
            # Quoted strings become str, while unquoted numbers become int or float.
            if isinstance(node.rhs, (int, float)) and not isinstance(node.rhs, bool):
                return True
        # Wlak through the sub-expressions created with AND, OR, NOT etc.
        for child in node.get_sub_nodes():
            children = child if isinstance(child, list) else [child]
            for item in children:
                if inspect(item):
                    return True
        return False
    return inspect(tree)

# Cancelled former Regex-based Spatial Operator Finder
# def has_spatial_operator(expr):
#     pattern = r"(s_overlaps|s_within|s_contains|s_crosses|s_disjoint|s_equals|s_intersects|s_touches)"
#     if re.match(pattern, expr):
#         return True

def has_spatial_operator(expr):
    root = parse(expr)
    def visit(value):
        # This base class covers S_INTERSECTS, S_OVERLAPS, S_WITHIN etc.
        if isinstance(value, ast.SpatialComparisonPredicate):
            return True
        # Recursively inspect all child nodes of the current AST node.
        if isinstance(value, ast.Node):
            return any(
                visit(child)
                for child in value.get_sub_nodes()
            )
        # Some AST structures may contain lists or tuples of values.
        if isinstance(value, (list, tuple)):
            return any(visit(item) for item in value)
        # Attributes, strings, numbers, dates etc. are not spatial operators.
        return False
    return visit(root)

# Cancelled former regex-based geometry type finder function
# def has_geometry_types(expr):
#     pattern = r"\b(point|multipoint|linestring|multilinestring|polygon|multipolygon|geometrycollection)\s*\(([^)]+)\)"
#     return bool(re.search(pattern, expr, re.IGNORECASE))

def has_geometry_types(expr):
    root = parse(expr)
    def visit(value):
        # All supported WKT geometry literals are represented by this class
        if isinstance(value, values.Geometry):
            return True
        # Recursively inspect all child nodes of the current AST node.
        if isinstance(value, ast.Node):
            return any(
                visit(child)
                for child in value.get_sub_nodes()
            )
        # Inspect list and tuple items as well, since some AST structures
        if isinstance(value, (list, tuple)):
            return any(visit(item) for item in value)
        # Attribute names, strings, numbers, and other literal values are not geometry objects.
        return False
    return visit(root)

# NoteForMe : Why this function never used?
def fix_geometries(expr):
    pattern = r"\b(point|multipoint|linestring|multilinestring|polygon|multipolygon|geometrycollection)\s*\(([^)]+)\)"
    def replace_geometry(match):
        geom_type = match.group(1)
        content = match.group(2)
        return f"st_geomfromtext('{geom_type}({content})')"
    result = re.sub(pattern, replace_geometry, expr, flags=re.IGNORECASE)
    return result

def add_crs_to_query(expr, epsg_code):
    # Match st_geomfromtext('...') — capture the quoted content
    pattern = r"st_geomfromtext\('([^']+)'\)"

    def add_srid(match):
        geom_text = match.group(1)
        return f"st_geomfromtext('{geom_text}', {epsg_code})"

    result = re.sub(pattern, add_srid, expr)
    return result

# Cancelled the old Regex-based function
# def quote_cql2_values(expr):
#     pattern = r"(\b\w+\b)\s*(=|!=|>|<|>=|<=|is null|is not null|<>|like|between|in|not like|not in)\s*([^'\s][^ ]*)"

#     def replacer(match):
#         field = match.group(1)
#         operator = match.group(2)
#         value = match.group(3)

#         # Skip if already quoted
#         if value.startswith("'") and value.endswith("'"):
#             return match.group(0)

#         return f"{field} {operator} '{value}'"

#     # print(f"(i) Info : CQL2 filter changed as : {re.sub(pattern, replacer, expr)}")
#     return re.sub(pattern, replacer, expr)

def iter_attributes(value):
    # An Attribute node is returned directly. 
    if isinstance(value, ast.Attribute):
        yield value
        return
    # Visit child nodes from left to right.
    if isinstance(value, ast.Node):
        for child in value.get_sub_nodes():
            yield from iter_attributes(child)
    # Some AST structures can contain Python lists, so their items must also be inspected.
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from iter_attributes(item)

# def append_pro_value(expr):
#     root = parse(expr)
#     # Find only the first attribute in the AST.
#     first_attribute = next(iter_attributes(root), None)
#     # Preserve the old function's behavior: if there is no attribute,return the original expression unchanged.
#     if first_attribute is None:
#         return expr
#     # The parser removes any surrounding double quotes from the attribute name. 
#     first_attribute.name = f"{first_attribute.name}.pro_value"
#     return render(root)

def append_pro_value(expr):
    root = parse(expr)
    attributes = list(iter_attributes(root))
    if not attributes:
        return expr
    for attribute in attributes:
        if not attribute.name.endswith(".pro_value"):
            attribute.name = f"{attribute.name}.pro_value"
    return render(root)

def quote_string(value):
    # Convert the value to a string and escape single quotes for CQL2.
    return "'" + str(value).replace("'", "''") + "'"


def render_literal(value, as_text=False):
    # Convert numeric and temporal literals to strings only when the
    # surrounding expression requires their values to be treated as text.
    if as_text and not isinstance(value, bool):
        # Convert integers and floats such as 10 and 10.5 to "10" and "10.5".
        if isinstance(value, (int, float)):
            value = str(value)
        # Convert date and datetime objects to ISO-formatted strings.
        elif isinstance(value, (date, datetime)):
            value = value.isoformat()
    # Render strings as single-quoted CQL2 literals.
    if isinstance(value, str):
        return quote_string(value)
    # Render Python None as the CQL2 NULL literal.
    if value is None:
        return "NULL"
    # Render booleans as CQL2 boolean literals rather than quoted strings.
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    # Render numbers without quotes when text conversion was not requested.
    if isinstance(value, (int, float)):
        return str(value)
    # Render an unconverted datetime as a CQL2 TIMESTAMP literal.
    if isinstance(value, datetime):
        return f"TIMESTAMP({quote_string(value.isoformat())})"
    # Render an unconverted date as a CQL2 DATE literal.
    if isinstance(value, date):
        return f"DATE({quote_string(value.isoformat())})"
    # Fail explicitly instead of silently producing an invalid expression
    # when an unsupported literal type is encountered.
    raise TypeError(f"Unsupported literal type: {type(value).__name__}")


def render(value, as_text=False):
    # Render an attribute/property reference as a double-quoted identifier.
    if isinstance(value, ast.Attribute):
        pro_value_suffix = ".pro_value"
        # Attributes modified by append_pro_value() represent a qualified
        # SQL-style name: "table_name".pro_value
        if value.name.endswith(pro_value_suffix):
            # Remove the suffix temporarily so that only the original attribute
            # name is enclosed in double quotes.
            table_name = value.name[:-len(pro_value_suffix)]
            # Escape double quotes that may be part of the identifier itself.
            table_name = table_name.replace('"', '""')
            return f'"{table_name}".pro_value'
        # All other attributes are rendered as ordinary quoted identifiers.
        return '"' + value.name.replace('"', '""') + '"'
    # Render binary comparisons such as =, <>, <, <=, >, and >=.
    if isinstance(value, ast.Comparison):
        return (
            f"{render(value.lhs, True)} {value.op.value} "
            f"{render(value.rhs, True)}"
        )
    # Render BETWEEN and NOT BETWEEN expressions.
    if isinstance(value, ast.Between):
        operator = "NOT BETWEEN" if value.not_ else "BETWEEN"
        return (
            f"{render(value.lhs)} {operator} "
            f"{render(value.low, True)} AND "
            f"{render(value.high, True)}"
        )
    # Render IN and NOT IN expressions.
    if isinstance(value, ast.In):
        operator = "NOT IN" if value.not_ else "IN"
        options = ", ".join(
            render(option, True)
            for option in value.sub_nodes
        )
        return f"{render(value.lhs)} {operator} ({options})"
    # Render LIKE, NOT LIKE, ILIKE, and NOT ILIKE expressions.
    if isinstance(value, ast.Like):
        negation = "NOT " if value.not_ else ""
        like_operator = "ILIKE" if value.nocase else "LIKE"
        return (
            f"{render(value.lhs)} {negation}{like_operator} "
            f"{render(value.pattern, True)}"
        )
    # Render spatial, temporal, and array predicates in function form,
    # such as S_INTERSECTS(...), T_AFTER(...), and A_CONTAINS(...).
    if isinstance(
        value,
        (
            ast.SpatialComparisonPredicate,
            ast.TemporalPredicate,
            ast.ArrayPredicate,
        ),
    ):
        # Temporal operands may contain date or datetime literals, so text
        # conversion is enabled only for temporal predicates.
        temporal = isinstance(value, ast.TemporalPredicate)
        return (
            f"{get_op(value).upper()}("
            f"{render(value.lhs, temporal)}, "
            f"{render(value.rhs, temporal)})"
        )
    # Convert a geometry value back to its WKT representation.
    if isinstance(value, values.Geometry):
        return shape(value).wkt
    # Convert an envelope value back to an ENVELOPE expression.
    if isinstance(value, values.Envelope):
        return (
            f"ENVELOPE({value.x1} {value.x2} "
            f"{value.y1} {value.y2})"
        )
    # Render a Python list as a CQL2 array-like list.
    if isinstance(value, list):
        return "[" + ", ".join(render(item) for item in value) + "]"
    # Handle remaining AST node types through their own templates.
    # This covers nodes such as AND, OR, NOT, IS NULL, IS NOT NULL,
    # functions, arithmetic operations, BBOX, and similar structures.
    if isinstance(value, ast.Node):
        arguments = []
        for child in value.get_sub_nodes():
            text = render(child)
            # Add parentheses around nested boolean combinations and
            # arithmetic expressions to preserve evaluation precedence.
            if isinstance(child, (ast.Combination, ast.Arithmetic)):
                text = f"({text})"
            arguments.append(text)
        return value.get_template().format(*arguments)
    # If the value is neither an AST node nor a special spatial object,
    # treat it as a literal and apply the requested text conversion.
    return render_literal(value, as_text)


def quote_cql2_values(expr):
    root = parse(expr)
    return render(root)

def validate_cql2(value):
    # print("(i) Value : ", value)

    # Check if the geometry referred as ~geom
    if value.find("~geom"):
        value = value.replace("~geom", "gmdt.geometry")

    # Check if it looks like a valid CQL2 expression
    # If it doesn't contain spaces or operators, it's probably missing quotes
    if not any(op in value for op in ['=', '>', '<', 's_intersects', 't_intersects', 's_overlaps', '{', 'op']):
        raise argparse.ArgumentTypeError(
            f"Invalid CQL2 filter: '{value}'\n"
            "Did you forget to wrap the filter in quotes?\n"
            "Correct usage: --filter \"\\\"bldg_usage\\\" = residential\""
        )
    if has_spatial_operator(value):
        return_val = value
        # print("RETURN_VAL", return_val)
    else:
        if has_unquoted_values(value):
            # print("Hola!")
            return_val = quote_cql2_values(value)
        else:
            return_val = value
    return return_val

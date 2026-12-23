# Extenral Libraries
import operator
#sorted_x = sorted(x, key=operator.attrgetter('score'))

db_types = ("postgresql", "oracledb")

type_of_effects = ("Ontological", "Spatial", "Semantic", "Temporal", "Visual", "Topological")


class QueryBlock:
    '''
    Query Block stores a set of query slices which may defined by a decision by user.
    These "Query Slices" can be bundle of elements used in SELECT-FROM, or in SELECT-JOINs expressions.
    In other words, a regular SQL Query atomized into pieces as fields or subqueries, and
    a query block is a category/bundle of these pieces. It is not a standalone SQL query.
    '''
    def __init__(self, name, type_of_effect, order_number, range_alias=None, description=None, domain_aliases=[], inner_query_blocks=[], select_elements=None, from_elements=None, join_elements=None, where_elements=None, group_elements=None, limoff_elements=None):
        self.name = name
        self.type_of_effect = type_of_effect
        self.order_number = order_number
        self.range_alias = range_alias
        self.description = description
        self.domain_aliases = domain_aliases
        self.inner_query_blocks = inner_query_blocks
        self.select_elements = select_elements
        self.from_elements = from_elements
        self.join_elements = join_elements
        self.where_elements = where_elements
        self.group_elements = group_elements
        self.limoff_elements = limoff_elements
    # Change this method KingMidas, it is too primitive...
    def __repr__(self):
        # Change here, it is too primitive
        selection_part, from_part, join_part, where_part = ("",)*4
        if self.description != None:
            header_comment = f"/* >>{self.name}<< STARTS HERE : {self.description} */\n"
        else:
            header_comment = f"/* >>{self.name}<< STARTS HERE */\n"
        if self.select_elements != None:
            selection_part = f"SELECT {self.select_elements} "
        else:
            selection_part = ""
        if self.from_elements != None:
            from_part = f"FROM {self.from_elements} "
        else:
            from_part = ""
        if self.join_elements != None:
            join_part = f"{self.join_elements} "
        else:
            join_part = ""
        if self.where_elements != None:
            where_part = f"WHERE {self.where_elements} "
        else:
            where_part = ""
        if self.group_elements != None:
            group_part = f"{self.group_elements} "
        else:
            group_part = ""
        if self.limoff_elements != None:
            limoff_part = f"{self.limoff_elements} "
        else:
            limoff_part = ""
        footer_comment = f"/* >>{self.name}<< ENDS HERE : */\n"
        query = header_comment + selection_part + from_part + join_part + where_part + group_part + limoff_part + footer_comment
        return query

class QueryBlocks:
    '''
    QueryBlocks is a series of QueryBlock class. It used to store multiple QueryBlock and print the series of SELECT, FROM, JOIN, WHERE statements within the order stored as ORDER_NUMBER.
    '''
    def __init__(self, *query_blocks):
        self.query_blocks = []
        self.select_elements = []
        for qb in query_blocks:
            self.query_blocks.append(qb)
        self.query_blocks = sorted(self.query_blocks, key=operator.attrgetter('order_number'))
        for qb in self.query_blocks:
            if qb.select_elements != None:
                for sl in qb.select_elements:
                    self.select_elements.append(sl)
    def __add__(self, qb):
        self.query_blocks.append(qb)
    def __iter__(self):
        return iter(self.query_blocks)
    def __len__(self):
        return len(self.query_blocks)
    def __getitem__(self, key):
        return self.query_blocks[key]
    def __repr__(self):
        sorted_query = ""
        selection_part = "SELECT "
        from_part = "FROM "
        join_part = ""
        where_part = ""
        count_where_elements = 0
        group_part = ""
        count_group_elements = 0
        limoff_part = ""
        count_limoff_elements = 0
        for qb in self.query_blocks:
            if qb.select_elements != None or qb.select_elements != "":
                selection_part += str(qb.select_elements) + ", "
            if qb.from_elements != None:
                from_part += str(qb.from_elements) + ", "
            if qb.join_elements != None:
                join_part += str(qb.join_elements) + " \n"
            if qb.where_elements != None:
                count_where_elements += 1
                where_part += str(qb.where_elements) + " AND "
            if qb.group_elements != None:
                count_group_elements += 1
                group_part += str(qb.group_elements) + ", "
            if qb.limoff_elements != None:
                count_limoff_elements += 1
                limoff_part += str(qb.limoff_elements) + " \n"
        selection_part = selection_part[:-2]
        from_part = from_part[:-2]
        limoff_part = limoff_part[:-2]
        if count_where_elements > 0:
            where_part = "WHERE " + where_part[:-4]
        if count_group_elements > 0:
            group_part = "GROUP BY " + group_part[:-2]
        return (selection_part + " " + from_part + join_part + where_part + group_part + limoff_part)

class CaseElement:
    '''
    A CaseElement can represent a CASE WHEN condition on its own.
    '''
    def __init__(self, condition=None, result=None, else_result=None):
        if else_result == None:
            self.condition = condition
            self.result = result
            self.else_result = None
        elif else_result != None:
            self.condition = None
            self.result = None
            self.else_result = else_result
        else:
            raise ValueError("Case element must be one of the WHEN or ELSE conditions.")

    def __repr__(self):
        if self.else_result == None:
            repr = f"WHEN {self.condition} THEN {self.result} "
        elif self.else_result != None:
            repr = f"ELSE {self.else_result} "
        return repr

class CaseElements:
    '''
    CaseElements are a serie of the CaseElement.
    '''
    def __init__(self, *case_elements):
        self.case_elements = []
        for case in case_elements:
            self.case_elements.append(case)
    def __repr__(self):
        repr = 'CASE  '
        for case in self.case_elements:
            if case.else_result == None:
                repr += f"{case} \n"
        for case in self.case_elements:
            if case.else_result != None:
                repr += f"{case} \n"
                break
        repr += "  END"
        return repr


class SelectElement:
    '''
    A SelectElement can be a CASE-WHEN statement or a simple field.
    '''
    def __init__(self, select_type="field", field=None, case=[], domain_alias=None, range_alias=None, coalesce=None, converter=None):
        self.select_type = select_type
        if self.select_type == "field":
            self.field = field
            self.domain_alias = domain_alias
            self.range_alias = range_alias
            self.coalesce = coalesce
            self.case = []
            self.converter = converter
        elif self.select_type == "case":
            self.case = case
            self.domain_alias = None
            self.range_alias = range_alias
            self.field = None
            self.coalesce = None
            self.converter = converter
        else:
            raise ValueError("Select Type must be a field or case.")
    def __repr__(self):
        if self.range_alias is None:
            rng_als = ""
        else: 
            rng_als = f" as {self.range_alias}"
        if self.select_type == "field":
            if self.domain_alias is None:
                if self.coalesce is not None:
                    # mid_slct = str("COALESCE("+self.field+", '"+self.coalesce+"')")
                    mid_slct = f"COALESCE({self.field}, '{self.coalesce}')"
                else:
                    # return str(self.field+rng_als)
                    mid_slct = f"{self.field}"
            elif self.domain_alias is not None:
                if self.coalesce is not None:
                    # return str("COALESCE("+self.domain_alias+"."+self.field+", '"+self.coalesce+"')"+rng_als)
                    mid_slct = f"COALESCE({self.domain_alias}.{self.field}, '{self.coalesce}')"
                else:
                    # return str(self.domain_alias+"."+self.field+rng_als)
                    mid_slct = f"{self.domain_alias}.{self.field}"
        elif self.select_type == "case":
            # return f"{self.case} {rng_als}"
            mid_slct = f"{self.case}"
        if self.converter is None:
            slct = mid_slct + rng_als
        else:
            slct = f"{self.converter}({mid_slct}) {rng_als}"
        return slct

class SelectElements:
    '''
    SelectElements is a serie of the SelectElement class.
    '''
    def __init__(self, *select_elements, distinct_on = None):
        self.select_elements = []
        self.distinct_on = distinct_on
        for slct in select_elements:
            self.select_elements.append(slct)
    def __repr__(self):
        if self.distinct_on != None:
            selection_part = f"DISTINCT ON ({self.distinct_on}) "
        else:
            selection_part = ""
        for slct in self.select_elements:
            selection_part += str(slct) + ", "
        selection_part = selection_part[:-2]
        return selection_part
    def __iter__(self):
        return iter(self.select_elements)
    def __len__(self):
        return len(self.select_elements)
    def __getitem__(self, key):
        return self.select_elements[key]
    def add(self, select_element):
        self.select_elements.append(select_element)

class FromElement:
    '''
    A FromElement can have another inner query or a simple table.
    '''
    def __init__(self, table=None, alias=None, inner_query_blocks=[]):
        if inner_query_blocks == []:
            self.table = table
            self.alias = alias
            self.inner_query_blocks = []
        elif table is None:
            self.table = None
            self.alias = None
            self.inner_query_blocks = inner_query_blocks
        else:
            raise ValueError("FromElement can only be a table or a SQL statement reference.")
    def __repr__(self):
        if self.inner_query_blocks == []:
            if self.alias ==None:
                return f"{str(self.table)} "
            else:
                return str(self.table+" as "+self.alias+" \n")
        elif self.inner_query_blocks is not None:
            for qry in self.inner_query_blocks:
                inners = f"( {qry} ) AS {qry.range_alias},\n"
            inners = inners[:-2]
            return inners

class FromElements:
    '''
    FromElements is a serie of the FromElement class.
    '''
    def __init__(self, *from_elements):
        self.from_elements = []
        for frm in from_elements:
            self.from_elements.append(frm)
    def __repr__(self):
        from_part = ""
        if len(self.from_elements) >= 1:
            for frm in self.from_elements:
                from_part = f"{str(frm)}, "
            from_part = from_part[:-2]
        else:
            from_part = ""
        return from_part

class JoinElement:
    '''
    A JoinElement may have another inner query or a simple join.
    '''
    def __init__(self, join_type="left", table=None, inner_query_block=None, domain_alias=None, range_alias=None, condition=None):
        self.join_type = join_type
        self.range_alias = range_alias
        self.condition = condition
        if inner_query_block is None:
            self.table = table
            self.domain_alias = domain_alias
            self.inner_query_block = []
        elif table is None:
            self.inner_query_block = inner_query_block
        else: 
            raise ValueError("Join Type can only accept inner query block or table.")
    def __repr__(self):
        if self.inner_query_block == []:
            return f"{str(self.join_type).upper()} JOIN {self.table} as {self.range_alias} ON {self.condition} "
        elif self.inner_query_block is not None:
            return f"{str(self.join_type).upper()} JOIN ({str(self.inner_query_block)}) as {self.range_alias} ON {self.condition} "

class JoinElements:
    '''
    FromElements is a serie of the FromElement class.
    '''
    def __init__(self, *join_elements):
        self.join_elements = []
        for jn in join_elements:
            self.join_elements.append(jn)
    def __repr__(self):
        join_part = ""
        for jn in self.join_elements:
            join_part = join_part + str(jn) + "\n"
        return join_part
    def add(self, join_element):
        self.join_elements.append(join_element)

class WhereElement:
    def __init__(self, condition=None, operator="and", inner_where_elements=None):
        self.condition = condition
        self.operator = operator
        self.inner_where_elements = inner_where_elements
    def __repr__(self):
        if self.inner_where_elements is None:
            whrs = f"{self.condition}  {self.operator} "
        elif self.inner_where_elements is not None:
            whrs = "(" + f"{self.inner_where_elements}" + ")  " + self.operator + " "
        return whrs

class WhereElements:
    def __init__(self, *where_elements):
        self.where_elements = []
        for whr in where_elements:
            self.where_elements.append(whr)
    def __iter__(self):
        return iter(self.where_elements)
    def __repr__(self):
        where_part = ""
        if len(self.where_elements) >= 1:
            for whr in self.where_elements:
                # if whr.inner_where_elements is None:
                #     where_part += f"{whr.condition}  {whr.operator} "
                # else:
                #     where_part += f"{whr.inner_where_elements}  {whr.operator} "
                where_part += str(whr)
            # Remove the last operator
            where_part = where_part[:-4]
        else:
            where_part = ""
        return where_part
    def add(self, where_element):
        self.where_elements.append(where_element)

class GroupElement:
        def __init__(self, field):
            self.field = field
        def __repr__(self):
            return f"{self.field}"

class GroupElements:
    def __init__(self, *group_elements):
        self.group_elements = []
        for grp_elm in group_elements:
            self.group_elements.append(grp_elm)
    def __repr__(self):
        group_part = ""
        if len(self.group_elements) >= 1:
            group_part = "GROUP BY "
            for grp_elm in self.group_elements:
                group_part += f"{str(grp_elm)}, "
            group_part = group_part[:-2]
        else:
            group_part = ""
        return group_part

class LimOffElement:
    def __init__(self, count, type="LIMIT"):
        self.count = count
        self.type = type
    def __repr__(self):
        if self.count == 0 or self.count == None:
            return ""
        else:
            return f"{self.type} {self.count}"

class LimOffElements:
    def __init__(self, *limoff_elements):
        self.limoff_elements = []
        # Order the array by considering type
        if limoff_elements[0].type == "LIMIT":
            self.limoff_elements.append(limoff_elements[0])
            self.limoff_elements.append(limoff_elements[1])
        else:
            self.limoff_elements.append(limoff_elements[1])
            self.limoff_elements.append(limoff_elements[0])
    def __repr__(self):
        limoff_part = ''
        for limoff in self.limoff_elements:
            limoff_part += f"{limoff} \n"
        return limoff_part

# Creates an instance 
class CombinationElement:
    '''
    This class gives the opportunity to combine multiple QueryBlocks as
    a combination using UNION, INTERSECT and EXCEPT options. To add "ALL" term
    after the combination method set "is_all" atrribute as true.
    '''
    def __init__(self, name, range_alias, type_of_effect, order_number, domain_query, range_query, type="UNION", is_all=None):
        self.name = name
        self.range_alias = range_alias
        self.type_of_effect = type_of_effect
        self.order_number = order_number
        self.domain_query = domain_query
        self.range_query = range_query
        self.type = type
        self.is_all = is_all
    def __repr__(self):
        if self.is_all is None or self.is_all is False:
            cmbntn_trm = f"{self.type}"
        else:
            cmbntn_trm = f"{self.type} ALL"
        
        return f"{self.domain_query}\n{cmbntn_trm}\n{self.range_query}"

#External Libraries
import sys

# Internal Libraries
from classes.sql_blocks import *

krnl_slct_gmtr_clmn = SelectElement(
        select_type = "field", 
        field = "gmdt.geometry", 
        range_alias="geom")

krnl_slct_objc_clmn = SelectElement(
        select_type = "field", 
        field = "objectid", 
        domain_alias="ftr", 
        range_alias="id")

krnl_slct_clss_clmn = SelectElement(
        select_type = "field", 
        field = "classname", 
        domain_alias="oc", 
        range_alias="class")

krnl_slct_nmsp_clmn = SelectElement(
        select_type = "field", 
        field = "alias",
        domain_alias = "ns",
        range_alias = "namespace")

krnl_slct_prpr_lod_clmn = SelectElement(
        select_type = "field", 
        field = "val_lod",
        domain_alias = "pro_lod",
        range_alias = "lod")


krnl_selects = SelectElements(
    krnl_slct_gmtr_clmn,
    krnl_slct_objc_clmn,
    krnl_slct_clss_clmn,
    krnl_slct_nmsp_clmn,
    krnl_slct_prpr_lod_clmn,
    
    distinct_on = "gmdt.id" #,
    # Concatenated alternative for the classname and the namespace alias
    # SelectElement(
    #     select_type = "field",
    #     field = "CONCAT(ns.alias,'_',oc.classname)",
    #     range_alias = "class2")
    )
krnl_froms = FromElements(
    FromElement(
        table="geometry_data", 
        alias="gmdt")
    )
krnl_joins = JoinElements(
    JoinElement(
        join_type= "left", 
        table="feature", 
        range_alias="ftr", 
        condition="ftr.id = gmdt.feature_id"),
    JoinElement(
        join_type= "left", 
        table="objectclass", 
        range_alias="oc", 
        condition="oc.id = ftr.objectclass_id"),
    JoinElement(
        join_type="left",
        table="namespace",
        range_alias="ns",
        condition="oc.namespace_id = ns.id"),
    JoinElement(
        join_type="left",
        table="property",
        range_alias="pro_lod",
        condition="pro_lod.val_geometry_id = gmdt.id AND pro_lod.datatype_id = 11 -- 11:GeometryProperty")
    )
krnl_whrs_in = WhereElements(
    WhereElement(
        condition="st_geometrytype(gmdt.geometry) != 'ST_MultiLineString'",
        operator="AND"
        ),
    WhereElement(
        condition="st_geometrytype(gmdt.geometry) != 'ST_Linestring'",
        operator="AND"
        ),
    WhereElement(
        condition="st_geometrytype(gmdt.geometry) != 'ST_GeometryCollection'")
    )
krnl_whrs = WhereElements(
    WhereElement(
        inner_where_elements = krnl_whrs_in,
        operator="AND"
        )
    )
krnl_query = QueryBlock(
    name = "kernel", 
    type_of_effect = "Spatial",
    order_number =  1, 
    range_alias = "gmdt",
    select_elements=krnl_selects, 
    from_elements=krnl_froms, 
    join_elements=krnl_joins,
    where_elements=krnl_whrs)
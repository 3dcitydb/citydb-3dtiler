#External Libraries
import sys
import os
from cql2 import Expr
import re

# Internal Libraries
from io_tools.yaml import write_yaml
from io_tools.folder import create_folder, check_custom_materials
from io_tools.yaml import read_yaml
from io_tools.tiles import generate_tiles
from io_tools.pg_plpgsql import copy_materials, drop_cascade_if_exists
from io_tools.pg_sql import read_sql_file
from database.pg_connection import run_sql, get_query_results
from classes.sql_blocks import *
from instances.kernel import krnl_query
from instances.material import *
from instances.attributes import qry_blck_pro_shll_text, qry_blck_pro_shll_num, qry_blck_pro_shll_date, pro_prnt_selects, qry_blck_pro_prnt # QueryBlock of the Shell query of Joins
from instances.nested_attributes import qry_blck_pro_nstd_shll1, qry_blck_pro_nstd_shll2, qry_blck_pro_nstd_add_text, qry_blck_pro_nstd_add_num, qry_blck_pro_nstd_add_date
from database.pg_connection import create_materialized_view, index_materialized_view, get_query_results, run_sql
from default_paths import get_base_path, get_shared_folder_path
from validators.validate_cql2 import validate_cql2, has_spatial_operator, has_geometry_types, fix_geometries, add_crs_to_query, append_pro_value_to_sql
from validators.validate_sql import validate_sql, append_pro_value_for_sql

def selected_attributes_to_list(selected_attributes):
    attributes_list = selected_attributes.split(",")
    return attributes_list

def create_tileset(args, output_path=None, recommended_mft=None, whrs=None, attributes_dict = None):
    # Set the default path of the shared folder
    shared_folders_path = os.path.join(os.getcwd(), "shared")
    # Read the advice file
    advice = read_yaml(get_shared_folder_path(), "advice.yml")
    # print("-o-o-o-o-o>>", attribute_list)
    # Drop the materials table if it is existing in DB
    drop_cascade_if_exists(args, "_materials_for_features")
    # Create the materials table on DB
    crt_mat, crt_mat_fl_nm = read_sql_file("standalone_queries", "create_materials_for_features_table.sql")
    run_sql(args, crt_mat, name=crt_mat_fl_nm)
    
    # Check for Custom Materials and copy the Materials and populate the relevant Views
    # Check if the user specified a custom style other than "materials_for_features"
    if args.custom_style == "materials_for_features.csv":
        custom_material = check_custom_materials()
    else:
        custom_material = check_custom_materials(args.custom_style)
        print("(i) Custom Material File specified.")
    
    # If the custom_material exists in the shared folder,
    #  then consider this file,
    #  otherwise use the default materials_for_features file in repository.
    if custom_material["exists"] == True:
        copy_materials(args, custom_material["file_path"])
    else:
        copy_materials(args)

    # Create & populate the views related with the style-mode
    crt_vw_mat_obj, crt_vw_mat_obj_fl_nm = read_sql_file("standalone_queries", "vw_material_by_objectclass.sql")
    run_sql(args, crt_vw_mat_obj, name=crt_vw_mat_obj_fl_nm)
    crt_vw_mat_pro, crt_vw_mat_pro_fl_nm = read_sql_file("standalone_queries", "vw_material_by_properties.sql")
    run_sql(args, crt_vw_mat_pro, name= crt_vw_mat_pro_fl_nm)
    crt_vw_mat_pro_mtchs, crt_vw_mat_pro_mtchs_fl_nm = read_sql_file("standalone_queries", "vw_material_by_properties_matches.sql")
    run_sql(args, crt_vw_mat_pro_mtchs, name=crt_vw_mat_pro_mtchs_fl_nm)
    crt_vw_mat_exstng, crt_vw_mat_exstng_fl_nm = read_sql_file("standalone_queries", "vw_material_as_existing_app.sql")
    run_sql(args, crt_vw_mat_exstng, name=crt_vw_mat_exstng_fl_nm)

    # No
    # Set the controller for the materials
    if args.style_mode == "no-style" and args.style_absence_behavior == 'fall-down':
        # If any filter is given, add the filter to the query
        if whrs != None:
            no_styling_addition.where_elements = whrs
        selected_styling_addition = no_styling_addition
    elif args.style_mode == "no-style" and args.style_absence_behavior == 'rise-up':
        raise ValueError('"No-Style" mode can not be used with the "rise-up" option.')
    elif args.style_mode == 'objectclass-based' and args.style_absence_behavior == 'fall-down':
        # If any filter is given, add the filter to the query
        if whrs != None:
            objectclass_falldown_addition.where_elements = whrs
        # print(objectclass_falldown_addition)
        selected_styling_addition = objectclass_falldown_addition
    elif args.style_mode == 'property-based' and args.style_absence_behavior == 'fall-down':
        # If any filter is given, add the filter to the query
        if whrs != None:
            properties_falldown_addition.where_elements = whrs
        selected_styling_addition = properties_falldown_addition
    elif args.style_mode == 'existing-appearances' and args.style_absence_behavior == 'fall-down':
        # If any filter is given, add the filter to the query
        if whrs != None:
            existing_app_falldown_addition.where_elements = whrs
        selected_styling_addition = existing_app_falldown_addition
    elif args.style_mode == 'existing-appearances' and args.style_absence_behavior == 'rise-up':
        raise Exception('"Existing-appearances" mode can not be used with the "rise-up" option.')
    elif args.style_mode == 'objectclass-based' and args.style_absence_behavior == 'rise-up':
        # If any filter is given, add the filter to the query
        if whrs != None:
            objectclass_riseup_addition.where_elements = whrs
        selected_styling_addition = objectclass_riseup_addition
    elif args.style_mode == 'property-based' and args.style_absence_behavior == 'rise-up':
        # If any filter is given, add the filter to the query
        if whrs != None:
            properties_riseup_addition.where_elements = whrs
        selected_styling_addition = properties_riseup_addition

    if args.vertical_offset != "0.0":
        offs = float(args.vertical_offset)
        # The first element in the SelectElements is geometry col. in kernel query.
        krnl_query.select_elements[0].field = f"st_translate(gmdt.geometry, 0, 0, {offs})"

    # Set the attributes in the following parts considering the relevant arguments.
    if args.attributes == 'none':
        print("(info): None of the attributes selected.")
        query = QueryBlocks(krnl_query, selected_styling_addition)
        # attribute_as_string = None
        attributes = None
    elif args.attributes == 'selected':
        # print("args.selected_atts : ", args.selected_attributes)
        attribute_list = selected_attributes_to_list(args.selected_attributes)
        # attribute_list = ['"'+attr+'"' for attr in attribute_list]
        # Following Queries will be used for the flat structure option
        if args.attribute_structure == 'flat':
            attr_slcts = SelectElements()
            attr_joins = JoinElements()
            for attr in attribute_list:
                if attr.find('"') != -1:
                    attr_quo = attr
                else:
                    attr_quo = '"'+attr+'"'
                # print("(i) Attr : ", attr)
                if attributes_dict[attr] in ('Code', 'String', 'Height'):
                    attr_slct = SelectElement(
                        field = "pro_value_text",
                        domain_alias = attr_quo,
                        range_alias = attr_quo,
                        coalesce = '-NA-'
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_text,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                elif attributes_dict[attr] in ('Boolean', 'Integer', 'Double', 'Measure'):
                    attr_slct = SelectElement(
                        field = "pro_value_num",
                        domain_alias = attr_quo,
                        range_alias = attr_quo,
                        coalesce = 0.0
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_num,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                elif attributes_dict[attr] in ('Timestamp'):
                    attr_slct = SelectElement(
                        field = "pro_value_date",
                        domain_alias = attr_quo,
                        range_alias = attr_quo,
                        coalesce = 0.0
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_date,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                attr_slcts.add(attr_slct)
                attr_joins.add(attr_join)
                # print("HERE--->:\n", attr_joins)
            selected_attribute_addition = QueryBlock(
                name = "selected attribute joins",
                type_of_effect = "semantic",
                order_number = 3,
                select_elements = attr_slcts,
                join_elements = attr_joins
                )
            query = QueryBlocks(krnl_query, selected_styling_addition, selected_attribute_addition)
            # print("args.selected_atts : ", args.selected_attributes)
            # attribute_as_string = ",".join(attribute_list)
            attributes = attribute_list
            # print("Attribute as String : ", attribute_as_string)
        elif args.attribute_structure == 'nested':
            attr_slcts = SelectElements()
            attr_joins = JoinElements()
            for attr in attribute_list:
                if attr.find('"') != -1:
                    attr_quo = attr
                else:
                    attr_quo = '"'+attr+'"'
                # print("(i) Attr : ", attr)
                if attributes_dict[attr] in ('Code', 'String'):
                    attr_slct = SelectElement(
                        field = "pro_value_text",
                        domain_alias = attr_quo,
                        range_alias = attr_quo
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_nstd_add_text,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                elif attributes_dict[attr] in ('Boolean', 'Integer', 'Double', 'Measure'):
                    attr_slct = SelectElement(
                        field = "pro_value_num",
                        domain_alias = attr_quo,
                        range_alias = attr_quo
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_nstd_add_num,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                elif attributes_dict[attr] in ('Timestamp'):
                    attr_slct = SelectElement(
                        field = "pro_value_date",
                        domain_alias = attr_quo,
                        range_alias = attr_quo
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_nstd_add_date,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND LOWER("+attr_quo+".pro_name) = "+ attr_quo.replace('"','\'')
                        )
                elif attributes_dict[attr] in ('Height'):
                    attr_slct = SelectElement(
                        field = "pro_value",
                        domain_alias = attr_quo,
                        range_alias = attr_quo
                        )
                    attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_nstd_shll2,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                        )
                attr_slcts.add(attr_slct)
                attr_joins.add(attr_join)
                # print("HERE--->:\n", attr_joins)
            selected_attribute_addition_as_nested = QueryBlock(
                name = "selected attribute joins as nested",
                type_of_effect = "semantic",
                order_number = 3,
                select_elements = attr_slcts,
                join_elements = attr_joins
                )
            query = QueryBlocks(krnl_query, selected_styling_addition, selected_attribute_addition_as_nested)
            # attribute_as_string = ",".join(attribute_list)
            attributes = attribute_list
            # attribute_as_string = attribute_as_string.lower()
            # print(cmb_pro_nstd)

    elif args.attributes == 'all':
        attr_slcts = SelectElements()
        attr_joins = JoinElements()
        print("Attribute_List : ", attributes_dict)

        if len(attributes_dict) > 0:
            if args.attribute_structure == 'flat':
                for attr in attributes_dict:
                    # print("Attribute : ", attr)
                    if attr.find('"') != -1:
                        attr_quo = attr
                    else:
                        attr_quo = '"'+attr+'"'
                    
                    if attributes_dict[attr] in ('Code', 'String', 'Height'):
                        attr_slct = SelectElement(
                            field = "pro_value_text",
                            domain_alias = attr_quo,
                            range_alias = attr_quo,
                            coalesce = '-NA-'
                            )
                        attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_text,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                        )
                    elif attributes_dict[attr] in ('Boolean', 'Integer', 'Double', 'Measure'):
                        attr_slct = SelectElement(
                            field = "pro_value_num",
                            domain_alias = attr_quo,
                            range_alias = attr_quo,
                            coalesce = 0.0
                            )
                        attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_num,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                        )
                    elif attributes_dict[attr] in ('Timestamp'):
                        attr_slct = SelectElement(
                            field = "pro_value_date",
                            domain_alias = attr_quo,
                            range_alias = attr_quo,
                            coalesce = "NULL"
                            )
                        attr_join = JoinElement(
                        inner_query_block = qry_blck_pro_shll_date,
                        range_alias = attr_quo,
                        condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                        )
                    attr_slcts.add(attr_slct)
                    attr_joins.add(attr_join)
                all_attribute_addition = QueryBlock(
                    name = "all attribute joins",
                    type_of_effect = "semantic",
                    order_number = 3,
                    select_elements = attr_slcts,
                    join_elements = attr_joins
                    )
                query = QueryBlocks(krnl_query, selected_styling_addition, all_attribute_addition)
                # attribute_as_string = ",".join(attr_list)
                attributes = attributes_dict.keys()
                # attribute_as_string = attribute_as_string.lower()
            elif args.attribute_structure == 'nested':
                for attr in attributes_dict:
                    if attr.find('"') != -1:
                        attr_quo = attr
                    else:
                        attr_quo = '"'+attr+'"'
                    # print("(i) Attr : ", attr)
                    if attributes_dict[attr] in ('Code', 'String'):
                        attr_slct = SelectElement(
                            field = "pro_value_text",
                            domain_alias = attr_quo,
                            range_alias = attr_quo
                            )
                        attr_join = JoinElement(
                            inner_query_block = qry_blck_pro_nstd_add_text,
                            range_alias = attr_quo,
                            condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                            )
                        # print("(i) qry_blck_pro_nstd_add_text : ", qry_blck_pro_nstd_add_text)
                    elif attributes_dict[attr] in ('Boolean', 'Integer', 'Double', 'Measure'):
                        attr_slct = SelectElement(
                            field = "pro_value_num",
                            domain_alias = attr_quo,
                            range_alias = attr_quo
                            )
                        attr_join = JoinElement(
                            inner_query_block = qry_blck_pro_nstd_add_num,
                            range_alias = attr_quo,
                            condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                            )
                    elif attributes_dict[attr] in ('Timestamp'):
                        attr_slct = SelectElement(
                            field = "pro_value_date",
                            domain_alias = attr_quo,
                            range_alias = attr_quo
                            )
                        attr_join = JoinElement(
                            inner_query_block = qry_blck_pro_nstd_add_date,
                            range_alias = attr_quo,
                            condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                            )
                    elif attributes_dict[attr] in ('Height'):
                        attr_slct = SelectElement(
                            field = "pro_value",
                            domain_alias = attr_quo,
                            range_alias = attr_quo
                            )
                        attr_join = JoinElement(
                            inner_query_block = qry_blck_pro_nstd_shll2,
                            range_alias = attr_quo,
                            condition = attr_quo + ".feature_id = ftr.id AND "+attr_quo+".pro_name = "+ attr_quo.replace('"','\'')
                            )
                    
                    attr_slcts.add(attr_slct)
                    attr_joins.add(attr_join)
                all_attribute_addition_as_nested = QueryBlock(
                    name = "all attribute joins",
                    type_of_effect = "semantic",
                    order_number = 3,
                    select_elements = attr_slcts,
                    join_elements = attr_joins
                    )
                query = QueryBlocks(krnl_query, selected_styling_addition, all_attribute_addition_as_nested)
                # attribute_as_string = ",".join(attr_list)
                attributes = attributes_dict.keys()
                # attribute_as_string = attribute_as_string.lower()
        else:
            query = QueryBlocks(krnl_query, selected_styling_addition)
            # attribute_as_string = None
            attributes  = None
    
    # Check the vertical offset available in the CSV file
    if args.vertical_offset_from_csv == True and args.style_mode == 'property-based':
        # If the style-mode is property-based and the CSV file contains offsets
        krnl_query.select_elements[0].field = f"st_translate(gmdt.geometry, 0, 0, COALESCE(mtr_prp_mtc.vertical_offset,mtr_oc.vertical_offset))"
        

    elif args.vertical_offset_from_csv == True and args.style_mode != 'property-based':
        # If the style-mode is different than property-based and the CSV file contains offsets
        krnl_query.select_elements[0].field = f"st_translate(gmdt.geometry, 0, 0, mtr_oc.vertical_offset)"

    if args.ignore_thematic_surfaces is True:
        no_thematic_surfaces = WhereElement(condition=f"oc.id not in (612,715,15,718,713,203,710,615,711,300,614,716,714,712,613,709,1503,1502,719)")
        krnl_query.where_elements.add(no_thematic_surfaces)

    # Add the filtering options
    # if limit & offset (start-index) 
    if args.limit is not None or args.start_index is not None:
        new_limit = LimOffElement(count=args.limit)
        new_offset = LimOffElement(type="OFFSET", count=args.start_index)
        new_limoff = LimOffElements(new_limit, new_offset)
        krnl_query.limoff_elements = new_limoff
        # print(krnl_query)

    # If the ID number specified as the Filtering option
    if args.id is not None:
        if args.id.count(",")  == 0:
            new_ids = WhereElement(condition=f"ftr.objectid = '{args.id}'")
        elif args.id.count(",") >= 1:
            setof_ids = []
            for nid in args.id.split(","):
                setof_ids.append(nid)
            # print(setof_ids)
            new_ids = WhereElement(condition=f"ftr.objectid IN {tuple(setof_ids)}")
        krnl_query.where_elements.add(new_ids)
        

    # If the Type name specified as the Filtering option
    if args.type_name is not None:
        if args.type_name.count(",") == 0:
            new_type_names = WhereElement(condition=f"oc.classname = '{args.type_name}'")
        elif args.type_name.count(",") >= 1:
            setof_type_names = []
            for typ in args.type_name.split(","):
                setof_type_names.append(typ.lower())
            new_type_names = WhereElement(condition=f"LOWER(oc.classname) IN {tuple(setof_type_names)}")
        krnl_query.where_elements.add(new_type_names)

    # If the Boundary-Box specified as the Filtering option
    if args.bbox is not None:
        # If only coordinates have been given
        # Check the advise and add the used CRS at the end.
        if len(args.bbox.split(",")) == 4:
            # advices = read_yaml(get_shared_folder_path(), "advice.yml")
            crs_code = advice["used_crs_code"]
            args.bbox += f",{crs_code}"
        elif len(args.bbox.split(",")) != 5:
            print("Error : Please check the Boundary Box parameter.")

        if len(args.bbox.split(",")) == 5:
            if args.bbox_mode == "intersects":
                # Only use the Boundary Boxes of geometries (fastest intersects method)
                new_bbox = WhereElement(condition=f"ST_MakeEnvelope({args.bbox}) && gmdt.geometry")
            elif args.bbox_mode == "intersects-precise":
                # First check if BBoxes are intersecting then check if actual geometry is intersecting.
                new_bbox = WhereElement(condition=f"ST_MakeEnvelope({args.bbox}) && gmdt.geometry AND st_intersects(ST_MakeEnvelope({args.bbox}), ST_ForceCollection(st_force2d(gmdt.geometry)))")
            elif args.bbox_mode == "contains":
                # Only use the Boundary Boxes of geometries (fastest contains method)
                # ! The Order is important here
                new_bbox = WhereElement(condition=f"gmdt.geometry @ ST_MakeEnvelope({args.bbox})")
            elif args.bbox_mode == "contains-precise":
                # First check if the given BBox is containing the geometry's bbox then check if the actual geometry is contained by Bbox.
                new_bbox = WhereElement(condition=f"gmdt.geometry @ ST_MakeEnvelope({args.bbox}) AND st_contains(ST_MakeEnvelope({args.bbox}), ST_ConcaveHull(st_forcecollection(st_force2d(gmdt.geometry)),0.5))")
        krnl_query.where_elements.add(new_bbox)

    if args.filter is not None:
        # print("(i) args.filter : ", args.filter)
        valid_filter = validate_cql2(args.filter)
        # print("(i) Valid Filter : ", valid_filter)
        cql2_filter = Expr(valid_filter)
        # print("(i) CQL2 Filter : ", cql2_filter)
        # First generate a SQL for the whole CQL2 expression.
        edited_query = cql2_filter.to_sql()
        # print("(i) Edited Query : ", edited_query)
        # Replace the wildcards.
        edited_query = edited_query.replace('"gmdt.geometry"', "gmdt.geometry")
        edited_query = edited_query.replace('"oc.classname"', "oc.classname")
        edited_query = edited_query.replace('"ns.alias"', "ns.alias")
        # Replace the BUFFER func. which is noıt recognized by CQL2 lib.
        edited_query = re.sub(r'"Buffer"\s*\(',"st_buffer(",edited_query,flags=re.IGNORECASE)

        if has_spatial_operator(valid_filter):
            # print("(i) Edited Query : ", edited_query)
            # Replace the BBOX with MakeEnvelope func.
            if "bbox" in edited_query.lower():
                edited_query = re.sub(r"\bbbox\b","ST_MakeEnvelope",edited_query,flags=re.IGNORECASE)
            # Check whether a geometry type exists
            if has_geometry_types(valid_filter):
                # advices = read_yaml(get_shared_folder_path(),"advice.yml")
                crs_code = advice["used_crs_code"]
                edited_query = add_crs_to_query(edited_query,crs_code)
        # Append the pro_value suffixes to the SQL.
        # print("(i) Attributes Dict : ", attributes_dict)
        edited_query = append_pro_value_to_sql(edited_query, valid_filter, attributes_dict)
        cql2_filter_as_sql = WhereElement(condition=edited_query)
        # print("(i) CQL2 As SQL : ", cql2_filter_as_sql)
        krnl_query.where_elements.add(cql2_filter_as_sql)

    if args.sql_filter is not None:
        valid_sql = validate_sql(args.sql_filter)
        # print("(i) Valid SQL : ", valid_sql)
        edited_query = append_pro_value_for_sql(valid_sql,attributes_dict)
        new_sql_filter = WhereElement(condition=edited_query)
        # print("(i) Kernel Query Where Elements : ", krnl_query.where_elements)
        # print("(i) New SQL Filter : ", new_sql_filter)
        krnl_query.where_elements.add(new_sql_filter)

    # Set the name of materialized view that would be used for tiling
    mv_name = "mv_geometries"

    #Test the Query
    # print("(i) Info : SQL Query : \n", query)
    
    crt_mv = create_materialized_view(mv_name, str(query))
    ind_mv = index_materialized_view(mv_name, 'geom')
    # print(crt_mv)
    run_sql(args, crt_mv, name=f"create_materialized_view (function) for {mv_name}")
    # ADD A TOTAL FEATURE COUNT CONTROLLER HERE
    
    # ADD A TOTAL FEATURE COUNT CONTROLLER HERE
    run_sql(args, ind_mv, name=f"index_materialized_view (function) for {mv_name}")
    # print("Attribute as String : ", attribute_as_string)
    # generate_tiles(args, mv_name, 'geom', 'material_data', output_path, recommended_mft, attribute_as_string)
    generate_tiles(args, mv_name, 'geom', 'material_data', output_path, recommended_mft, attributes)

def tile(args):
    # Set the default path of the shared folder
    shared_folders_path = os.path.join(os.getcwd(), "shared")
    # Read the advice file
    advice = read_yaml(get_shared_folder_path(), "advice.yml")
    # print(args.separate_tilesets)
    if args.separate_tilesets is not None:
        if args.separate_tilesets == "objectclass":
            objectclass_list = [oc for ns in advice["namespaces"] for oc in ns["objectclasses"]]
            for oc in objectclass_list:
                # Create a folder with the same name of the objectclass
                if args.output_folder == "shared":
                    oc_path = create_folder(get_shared_folder_path(), oc["name"])
                else:
                    custom_path = os.path.join(get_shared_folder_path(), args.output_folder)
                    oc_path = create_folder(custom_path, oc["name"])
                # Set a Where condition for each calculator query that filters objectclasses
                cndtn = f"oc.classname = '{oc["name"]}'"
                whrs_oc = WhereElements(WhereElement(condition = cndtn))
                # print("HERE IS THE WHERE COND:", whrs_oc)
                create_tileset(args, output_path=oc_path, recommended_mft=oc["recommended_mft"], whrs=whrs_oc, attributes_dict = oc["properties"])
        elif args.separate_tilesets == "namespace":
            namespace_list = [ns for ns in advice["namespaces"]]
            for ns in namespace_list:
                #Create a folder with the same name of the namespaces
                if args.output_folder == "shared":
                    ns_path = create_folder(get_shared_folder_path(), ns["alias"])
                else:
                    custom_path = os.path.join(get_shared_folder_path(), args.output_folder)
                    ns_path = create_folder(custom_path, ns["alias"])
                # Set a Where condition for each calculator query that filters namespaces
                cndtn = f"ns.alias = '{ns["alias"]}'"
                whrs_ns = WhereElements(WhereElement(condition = cndtn))
                create_tileset(args, output_path=ns_path, recommended_mft=ns["recommended_mft"], whrs=whrs_ns)
    else:
        # advice_summary = summarize_advice(args)
        if args.output_folder == "shared":
            tileset_path = get_shared_folder_path()
        else:
            custom_path = os.path.join(get_shared_folder_path(), args.output_folder)
            tileset_path = custom_path
        # print(advice["recommended_mft"])
        # create_tileset(args, output_path=tileset_path, recommended_mft=advice["recommended_mft"], attribute_list = advice_summary["attribute_list"])
        attributes_dict = {}
        for ns in advice["namespaces"]:
            for oc in ns["objectclasses"]:
                # props.extend(oc["properties"])
                for prop in oc["properties"]:
                    attributes_dict[prop] = oc["properties"][prop]
        # print("attributes_dict : ", attributes_dict, len(attributes_dict))
        # props = list(set(props))
        create_tileset(args, output_path=tileset_path, recommended_mft=advice["recommended_mft"], attributes_dict = attributes_dict)
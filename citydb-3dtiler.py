#!/usr/bin/env python3

# External Libraries
import argparse
import os

# Internal Libraries
from advise_main import advise
from tile_main import tile
from io_tools.folder import check_file_in, create_folder
from default_paths import get_base_path, get_shared_folder_path
# from validators.validate_cql2 import validate_cql2
# from validators.validate_sql import validate_sql
# from custom_checks import check_arguments

# Added as a future task : Customizing the main help document.
def help():
    print("Welcome to the help doc.")

def main():
    # Add the main parser
    parser = argparse.ArgumentParser(
    prog="citydb-3dtiler", \
    description="citydb-3dtiler: Generates 3D Tiles by connecting to a 3DCityDB (v5) database instance with the provided custom arguments.")
    parser.add_argument("--tilers-path", help="Set the absolute/relative path of the selected 3D Tile Generator software.", metavar="File Path of the 3D Tiler", nargs="?", default="tiler_app/")
    parser.add_argument("--tiler-app", help="Choose one of the compatible 3D Tile Generator app.", default="pg2b3dm", choices=["pg2b3dm", "py3dtiles"])
    parser.add_argument("--ignore-thematic-surfaces", help="ignores the thematic surfaces that descend from AbstractThematicSurface, such as WallSurface, WindowSurface etc.", action=argparse.BooleanOptionalAction, default=False)

    # Subparsers used to gather together the command related arguments
    subparsers = parser.add_subparsers(help="Select one of the operations: advise, tile.", dest="command")

    # Advise command uses it"s own arguments
    parser_advise = subparsers.add_parser("advise", help="generates Advice document(s) for the existing dataset.")
    #parser_advise.add_argument("--consider-appearances", action=argparse.BooleanOptionalAction, default=False)
    parser_advise.add_argument("-o", "--output-file", metavar="Output File Name", nargs="?", default="advice.yml")
    

    # Tile command uses it"s own arguments
    parser_tile = subparsers.add_parser("tile", help="generates 3DTiles from the existing dataset.")
    parser_tile.add_argument("--separate-tilesets", help="exports separate tilesets for each objectclass or namespace", nargs="?", default=None, choices=["objectclass", "namespace"])
    parser_tile.add_argument("--style-mode", help="Select one of the available style-mode options.", choices=["existing-appearances", "property-based", "objectclass-based", "no-style"], default="objectclass-based")
    parser_tile.add_argument("--style-absence-behavior", help="If you want to change the appearance selection behavior of the tiling app, select one of the possible options. Default option is 'fall-down', which means that if you select a 'property-based' styling mode and there are no available predefined properties (in materials_for_features.csv file) that match your object, the tiling tool will automatically select the next styling mode ('objectclass-based' style mode) for the  instance.", choices=["fall-down", "rise-up"], default="fall-down")
    parser_tile.add_argument("-o", "--output-folder", help="Set the folder for the 3DTiles. Default value is the 'shared' folder.", metavar="Output Folder", nargs="?", default="shared")
    parser_tile.add_argument("--transparency", help="Choose of the possible options. Please consider that transparency values might vary regarding to the selected tiler application.", choices=["blend", "mask", "opaque"], default="opaque")
    parser_tile.add_argument("--custom-style", help="If you want to provide a custom style file (any CSV file not named 'materials_for_features'), you can specify the file name (inc. file extension : CSV) using this argument.", metavar="Name of the custom style file", nargs="?", default="materials_for_features.csv")
    parser_tile.add_argument("-a", "--attributes", help="Select which attributes should be represented in the 3D Tiles.", choices=["none", "selected", "all"], default="none")
    parser_tile.add_argument("--selected-attributes", help="Specify the selected attributes using the \"namespace__propertyName\" naming pattern and separate them with commas without spaces (for exp: \"con__height\"). You can also check the advise document to see available attributes.", metavar="Comma separated list of the selected attributes", nargs="?", default="none")
    parser_tile.add_argument("--attribute-structure", help="If you want to view the attributes as a flat/tabular data structure, select the “flat” option (default). If you want to view them as a nested structure, just as they are (in a JSON-like stucture), select the “nested” option.", choices=["flat", "nested"], default="flat")
    parser_tile.add_argument("--tiles-version", help="If you want to create the 3DTiles using a different version (in default 1.1), specify the version name (as 1.0).", choices=["1.0","1.1"], default="1.1")
    parser_tile.add_argument("--vertical-offset", help="Specify the vertical offset as a float number (for exp. 0.15 / -1.25).", nargs="?", default="0.0")
    parser_tile.add_argument("--vertical-offset-from-csv", help="Consider the CSV file to assign different vertical offsets for different objectclasses or feature groups with specific properties.", action=argparse.BooleanOptionalAction, default=False)
    
    # Database authorization information gathered as a group,
    # so the group arguments can be used both of the commands.
    db_group = parser.add_argument_group("database-connection")
    db_group.add_argument("-H", "--db-host", metavar="Hostname", help="Type the name or the IP address of the database host machine.")
    db_group.add_argument("-P", "--db-port", metavar="Port Number", help="Type the port number of the database.", type=int, default=5432)
    db_group.add_argument("-d", "--db-name", metavar="Database Name", help="Type the database name.")
    db_group.add_argument("-S", "--db-schema", metavar="Schema", help="Type the schema name on the database.", default="citydb")
    db_group.add_argument("-u", "--db-username", metavar="Username", help="Type the username for the database.")
    db_group.add_argument("-p", "--db-password", metavar="Password", help="Type the password for the database.")

    # Filtering options that allow you to create subsets of the current dataset
    fltr_group = parser.add_argument_group("filter-options")
    fltr_group.add_argument("--limit", metavar="Limit", help="Specify a limit number to reduce the selected features.", type=int)
    fltr_group.add_argument("--start-index", metavar="Start Index", help="Specify the starting index (Offset) of the selected features.", type=int, default=0)
    fltr_group.add_argument("-i", "--id", metavar="ID Number(s)", help="ID number of a specific feature or ID numbers of a bunch of features. Use comma as id number separator for multiple inputs and do not add space character between the id numbers (i.e. --id 9876,1234,8765,2345).")
    fltr_group.add_argument("-t", "--type-name", metavar="Type Name(s) / Objectclasses", help="Type name of the features or a set of type names (aka ObjectClass names). Use comma as TypeName separator for multiple inputs and do not add space character between the type names(i.e. --type-name WallSurface,RoofSurfaceSurface,GroundSurface).")
    fltr_group.add_argument("-b", "--bbox", metavar="Boundary Box", help="A bounding box element containing the x_min, y_min, x_max, y_max, and SRID values, to be used as the filtering geometry. If the SRID value is not specified, than the current SRID (CRS/SRS Code Number) in the database will be assumed as the common CRS. Use comma as separator and do not add space character between the min/max values.")
    fltr_group.add_argument("--bbox-mode", metavar="Boundary Box Mode", help="Specify the method of the boundary box usage as the filtering geometry.", choices=["intersects","intersects-precise","contains", "contains-precise"], default="intersects" )
    # fltr_group.add_argument("-f", "--filter", metavar="CQL2 Filter", help="CQL2 filter expression. IMPORTANT: Must be wrapped in quotes! Example: --filter \"bldg_usage = '1100'\". Use the feature and attribute names described in the advise.yml file. Note : Use '~geom' to refer to the geometry column. Tip : If the selected spatial operator does not work with the 3D geometries, try to use : 'st_envelope(~geom)'")
    fltr_group.add_argument("-f", "--filter", metavar="CQL2 Filter", help="CQL2 filter expression. The entire expression must be enclosed in double quotes (\"), and any double quotes used within the expression must be preceded by an escape character (\\). The terms ~geom, ~class and ~namespace can be used as wildcards to refer the relevant columns (geometry, classname, namespace.alias). Example: --filter \"\\\"bldg_usage\\\" = 1100 AND S_INTERSECTS(~geom, POINT(29.52 41.38) )\"")
    fltr_group.add_argument("--sql-filter", metavar="SQL Filter", help="SQL Filter. It accepts WHERE conditions just as they are written in standard SQL queries. The entire expression must be enclosed in double quotes (\"), and any double quotes used within the expression must be preceded by an escape character (\\). The terms ~geom, ~class and ~namespace can be used as wildcards to refer the relevant columns (geometry, classname, namespace.alias). Example: --filter \"\\\"bldg_usage\\\" = 1100 AND st_intersects(~geom, st_geomfromtext('POINT(29.52 41.38)') )\"")

    # Time to parse the arguments
    args = parser.parse_args()

    # print(args)
    # User arguments forwarded to the relevant functions.
    if args.command == "advise":
        # print(args)
        advise(args)
    elif args.command == "tile":
        # Check if the advise command executed once or not.
        #  If not, try to run it first.
        if args.output_folder == "shared":
            advice_file = check_file_in("advice.yml", get_shared_folder_path())
        else:
            create_folder(get_shared_folder_path(), args.output_folder)
            #custom_folders_path = os.path.join(get_shared_folder_path(), args.output_folder)
            advice_file = check_file_in("advice.yml", get_shared_folder_path())
        if advice_file["exists"] == True:
            tile(args)
        else:
            args.output_file = 'advice.yml'
            advise(args)
            tile(args)
    else:
        print("Please select one of the available commands : advise, tile. Otherwiser add -h or --help to get help.")

if __name__ == "__main__":
    main()
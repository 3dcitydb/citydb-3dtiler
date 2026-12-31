# Tokio Takeshiba Dataset - Test Procedure - Sample Commands

## Taking Advise (Inspecting Dataset)

### T001 - Advise

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
advise 2>&1 | tee shared/log_t001.txt
```

### T002 - Advise wo thematic surfaces

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
advise \
2>&1 | tee shared/log_t002.txt
```

## Tiling with Filter Options

### T003 - Just Tile

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
tile \
--vertical-offset-from-csv \
2>&1 | tee shared/log_t003.txt
```

### T004 - Tile wo thematic surfaces

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
tile \
--vertical-offset-from-csv \
2>&1 | tee shared/log_t004.txt
```

### T005 - Tile only specific buildings

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--id bldg_52945d0d-a897-4d55-b35c-a8bcca773e53,bldg_4e9cedb2-e1b8-48f6-9c04-b862aca365f1,bldg_5420c7f5-3f1a-4314-9cb6-3e25a2374b59 \
--type-name Building \
tile \
2>&1 | tee shared/log_t005.txt
```

### T006 - Tile only 10K objects after the first 3K

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--limit 10000 --start-index 3000 \
tile 2>&1 | tee shared/log_t006.txt
```

### T007 - Tile only the objects in the BBOX

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--bbox 139.6873,35.6863,139.6991,35.6956 \
--filter "~namespace <> 'dem' AND ~namespace <> 'wtr' AND ~namespace <> 'luse'" \
--ignore-thematic-surfaces \
tile \
2>&1 | tee shared/log_t007.txt
```

### T008 - Tile only the objects precisely in the BBOX

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--bbox 139.6873,35.6863,139.6991,35.6956,6697 \
--bbox-mode contains-precise \
--filter "~namespace <> 'dem' AND ~namespace <> 'wtr' AND ~namespace <> 'luse'" \
--ignore-thematic-surfaces \
tile 2>&1 | tee shared/log_t008.txt
```

## Customization in Tiling

### T009 - Tile with specific attributes & CQL2

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--filter " \"gen_大字・町コード\" in ('1', '13', '19', '5') " \
tile \
--attributes selected \
--selected-attributes gen_大字・町コード,bldg_usage,bldg_storeysaboveground,con_height__con_value \
2>&1 | tee shared/log_t009.txt
```

### T010 - Tile with specific attributes & SQL Filter

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--sql-filter "bldg_usage like '4__' AND st_intersects(st_buffer(st_geomfromtext('LineString (139.70634 35.68923,139.70675 35.69,139.70178 35.69223,139.70051 35.69258,139.70022 35.69382,139.70146 35.69358,139.70583 35.69245,139.70674 35.69406,139.70749 35.69793)', 6697), 0.0003), ~geom)" \
tile \
--attributes selected \
--selected-attributes con_height__con_value,gen_地区計画,bldg_usage \
2>&1 | tee shared/log_t010.txt
```


### T011 - Separate Tilesets by considering objectclasses

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
tile \
--separate-tilesets objectclass \
2>&1 | tee shared/log_t011.txt
```

### T012 - Separate Tilesets by considering namespaces

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
tile \
--separate-tilesets namespace \
2>&1 | tee shared/log_t012.txt
```


### T013 - Tile without Styling and with custom folder

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace <> 'dem' AND ~namespace <> 'tun' AND ~namespace <> 'wtr'" \
tile \
--style-mode no-style \
--output-folder withnostyle \
2>&1 | tee shared/log_t013.txt
```

### T014 - Tile with custom style and transparency

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace <> 'dem' AND ~namespace <> 'tun' AND ~namespace <> 'wtr'" \
tile \
--custom-style tum_colors_transparent.csv \
--transparency blend \
2>&1 | tee shared/log_t014.txt
```

### T015 - Tile with property based styling method

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace != 'dem' AND ~namespace !=  'wtr' AND ~namespace != 'tun'" \
tile \
--style-mode property-based \
--attributes selected \
--selected-attributes core_name,"gen_町・丁目コード",bldg_class,bldg_usage \
2>&1 | tee shared/log_t015.txt
```

### T016 - Tile with all attributes in flat structure

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace != 'dem' AND ~namespace !=  'wtr' AND ~namespace != 'tun' AND ~namespace != 'luse'" \
tile \
--attributes all \
2>&1 | tee shared/log_t016.txt
```

### T017 - Tile with all attributes in nested structure

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace != 'dem' AND ~namespace !=  'wtr' AND ~namespace != 'tun' AND ~namespace != 'luse'" \
tile \
--attributes all \
--attribute-structure nested \
2>&1 | tee shared/log_t017.txt
```

### T018 - Tile using version 1.0

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace != 'dem' AND ~namespace !=  'wtr' AND ~namespace != 'tun' AND ~namespace != 'luse'" \
tile \
--attributes selected \
--attribute-structure nested \
--selected-attributes core_name,"gen_町・丁目コード",bldg_class,bldg_usage,con_height \
--tiles-version 1.0 \
2>&1 | tee shared/log_t018.txt
```

### T019 - Tile with lod filter 

```bash
time python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--ignore-thematic-surfaces \
--sql-filter "~namespace !=  'wtr' AND ~namespace != 'tun' AND ~namespace != 'luse' AND ~lod = '3'" \
tile \
-a selected \
--selected-attributes "gen_町・丁目コード",bldg_usage \
--style-mode property-based \
--vertical-offset-from-csv \
2>&1 | tee shared/log_t019.txt
```

<!-- ## T001

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--type-name Building \
tile \
--attributes selected \
--selected-attributes "gen_町・丁目コード" \
--tiles-version 1.0

## T002

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--type-name Building \
tile \
--attributes selected \
--selected-attributes "gen_地区計画","gen_町・丁目コード","gen_説明注記" \
--tiles-version 1.0

## T003

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--type-name Building \
tile \
--attributes all

# T006

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--filter '"con_height__con_value" > 15' \
tile \
--attributes selected \
--selected-attributes "gen_町・丁目コード","con_height__con_value"

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--filter 'con_height__con_value > 15' \
tile \
--attributes selected \
--selected-attributes "gen_町・丁目コード","con_height__con_value"

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--filter '"gen_町・丁目コード" > 4' \
tile \
--attributes selected \
--selected-attributes "gen_町・丁目コード","con_height__con_value" \
--tiles-version 1.0


# T007

python3 citydb-3dtiler.py \
--db-host 172.17.0.2 --db-port 5432 \
--db-name citydb-visualizer \
--db-schema citydb \
--db-username tester --db-password 123456 \
--sql-filter " \"gen_町・丁目コード\" > 4 AND ST_INTERSECTS(ST_BUFFER(ST_GEOMFROMTEXT('LineString(139.752314 35.662958, 139.755611 35.662007, 139.756337 35.661610)', 6697), 0.0003), ~geom) " \
tile \
--attributes selected \
--selected-attributes "gen_町・丁目コード","con_height__con_value" -->
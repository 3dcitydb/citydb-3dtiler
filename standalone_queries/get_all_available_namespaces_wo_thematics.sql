-- Get all the available namespaces in the database
-- including the objectlasses
-- and top-level and sub-level features
-- and their existing properties

SELECT 
    json_object_agg(pros4.namespace, pros4.class)
FROM
    (
    SELECT 
        pros3.namespace,
        json_object_agg(pros3.classname, pros3.properties) as class
    FROM
    (
        SELECT
            pros2.namespace,
            pros2.classname,
            json_build_object('properties', json_agg(pros2.key)) as properties
        FROM
            (
            SELECT 
                pros.namespace,
                pros.classname,
                pros.key
            FROM 
                (
                SELECT 
                    ns_4_oc.alias as namespace,
                    oc.classname,
                    CASE
                        WHEN NULLIF(CONCAT(ns2.alias, '_', pro2.name), '_') IS NULL
                            THEN NULLIF(LOWER(CONCAT('"',ns.alias, '_', pro.name,'"')), '"_"')
                        ELSE
                            LOWER(CONCAT('"',ns2.alias, '_', pro2.name, '__', ns.alias, '_', pro.name,'"'))
                    END as key
                FROM feature as ftr
                LEFT JOIN objectclass as oc ON
                    oc.id = ftr.objectclass_id
                LEFT JOIN namespace as ns_4_oc ON
                    ns_4_oc.id = oc.namespace_id
                LEFT JOIN property as pro ON
                    pro.feature_id = ftr.id
                    AND pro.datatype_id not in (10, 11) -- 'GeometryProperty', 'FeatureProperty'
                LEFT JOIN namespace as ns ON
                    ns.id = pro.namespace_id
                LEFT JOIN datatype as dt ON
                    dt.id = pro.datatype_id
                LEFT JOIN property as pro2 ON
                    pro2.id = pro.parent_id
                LEFT JOIN namespace as ns2 ON
                    ns2.id = pro2.namespace_id
                -- Added here because some of the features don't have a direct reprentation, but only thematic surfaces
                LEFT JOIN geometry_data as gd ON
                    gd.feature_id = ftr.id
                WHERE gd.id is not NULL 
                    -- Ignores the objectclasses that descend from AbstractThematicSurface.
                    AND oc.id not in (612,715,15,718,713,203,710,615,711,300,614,716,714,712,613,709,1503,1502,719)
               ) pros
            GROUP BY pros.namespace, pros.classname, pros.key
            ORDER BY pros.namespace, pros.classname ASC
            ) as pros2
        GROUP BY pros2.namespace, pros2.classname
    ) as pros3
    GROUP BY pros3.namespace
    ) as pros4


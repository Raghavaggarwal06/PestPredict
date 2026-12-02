# Competitive workflow research

Reviewed December 1, 2026. Source details and access limitations are recorded in [RESEARCH_SOURCES.md](RESEARCH_SOURCES.md). Vendor statements below describe documented workflows, not independent measurements of accuracy or savings. No vendor application was purchased or privately accessed.

| Product | Inspected workflow / automation | Inputs, review and exports | Implication for PestPredict |
|---|---|---|---|
| PIX4Dfields | Magic Tool uses a boundary/grid, optional selection description, Select/Ignore examples, cleanup and conversion | Orthomosaic/index layers; edit cells, buffer; targeted operations include boundaries/obstacles and equipment-specific exports | Avoid per-field example selection at inference, while retaining operator review. Do not imply PIX4D lacks AI |
| DroneDeploy | Mapping, plant-health layers and farm-management integration | RGB/multispectral mapping; GeoTIFF/JPG and plan-dependent vector export; Climate FieldView integration | Broad mapping platform; inspected material is not proof of a universal crop/weed segmentation model |
| Agremo | AI Weed Detection is a documented service workflow; analytics feed its spraying tool | Uploaded maps and crop information; analysis/review, shapefile and other advertised prescription outputs | Automated weed analytics already exist commercially; automation is not unique to this prototype |
| Solvi | PlantAI weed detections and index/PlantAI-based prescription grids | Machinery working-width/grid settings, rotation, cell layout and export options | Emulate explicit review state and clear source-layer provenance, not interface assets |
| DJI Terra | Multispectral reconstruction, recognition review and NDVI-based prescription workflow | Sensor imagery, indices, editable areas, boundary/calibration points and DJI ecosystem workflows | NDVI prescriptions are not equivalent to verified weed segmentation. Exact equipment semantics matter |
| OpenDroneMap / WebODM | RGB/multispectral orthophoto creation, optional radiometric normalization | Multicamera bands processed together; orthophoto bands and GIS outputs | Reconstruction upstream of our inference; do not represent stitching as weed classification |
| QGIS | General raster/vector conversion and spatial processing | Polygonize, projected area/buffer, clipping and vector export | Reuse transparent GIS concepts; core tools do not themselves establish agronomic labels |

Primary references: [Magic Tool](https://support.pix4d.com/hc/en-us/articles/7886486253213), [targeted operations](https://support.pix4d.com/hc/en-us/articles/11186798543261), [DroneDeploy agriculture](https://www.dronedeploy.com/blog/how-to-use-dronedeploy-during-the-growing-season), [Agremo prescriptions](https://www.agremo.com/farming-tools/prescription-map-for-precision-spraying/), [Solvi prescriptions](https://help.solvi.ag/article/113-getting-started-with-prescription-files), [DJI guide](https://support.dji.com/help/content?customId=en-us03400005201&documentType=artical&lang=en&paperDocType=paper&re=US&spaceId=34), [ODM multispectral](https://docs.opendronemap.org/multispectral/), [QGIS polygonization](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/gdal/rasterconversion.html).

## Pricing and limitations

The inspected [Solvi pricing page](https://solvi.ag/pricing/) lists annual Starter €1,499 / $1,849, Professional €2,999 / $3,699 and Enterprise €7,499 / $9,249, with credits and analysis-area conditions. Treat these as a dated vendor listing, not a purchase quote. No comparable current numerical price was verified for the other products; do not invent a cost comparison. Crop, sensor, growth-stage, account-plan and equipment constraints need checking for each workflow.

## Equipment integration: exact formats, not extensions

PIX4D's [Hylio-specific guide](https://support.pix4d.com/hc/hylio-agrosol-gcs-boundary-mission-pix4dfields) describes typed spraying, obstacle and no-spray geometry in an AgroSol boundary mission, with rate set in AgroSol. Its [general export guide](https://support.pix4d.com/hc/en-us/articles/11317942862109) also mentions variable-rate exports with companion boundary files, while the dedicated guide says boundary-only support. This documentation/version discrepancy is a reason to verify the exact target platform and schema, not implement an assumed generic GeoJSON mission.

[DJI's Terra guide](https://support.dji.com/help/content?customId=en-us03400005201&documentType=artical&lang=en&paperDocType=paper&re=US&spaceId=34) describes crop/NDVI parameters, boundaries, calibration and transfer within its ecosystem. Our WGS84 polygons have none of the verified mission metadata, application parameters or validated import testing required to claim Agras compatibility. **No vendor-specific exporter is implemented.**

## Highest-impact feasible gaps

- Local, reproducible inference with explicit data/weight attribution and no mandatory per-field training clicks.
- Evidence alongside imagery: complete-set metrics, difficult examples and known domain limits.
- Probability/prediction/candidate geometry separation, including visible handling of empty predictions.
- Privacy-preserving saved-region review for large private surveys.

Potential willingness to pay, operator time savings, deployment cost, herbicide reduction and superiority over existing tools are **business hypotheses** requiring interviews and independent field trials. This implementation does not establish them.

## Video review limits

YouTube was searched for Magic Tool, prescriptions, multispectral reconstruction, UAV weed segmentation, spot spraying and agricultural GIS. Accessible metadata/descriptions and linked official written instructions were reviewed. Playback/transcripts were unavailable for the referenced videos; **no claim is made to have watched them**. The new UI is original and does not copy vendor logos, visual assets or protected layouts.

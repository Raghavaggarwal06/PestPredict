"""Build the machine-readable audit from reviewed triage and pinned source evidence.

A successful metadata page is never counted as a verified image download.
"""

from __future__ import annotations
import csv
import json
from pathlib import Path

FIELDS = [
    "entry_id",
    "name",
    "official_url",
    "publication_source",
    "download_availability",
    "license",
    "commercial_restrictions",
    "redistribution_restrictions",
    "total_images_scenes",
    "independent_fields_sites",
    "locations",
    "crop_species",
    "weed_species",
    "acquisition_dates_growth",
    "modality",
    "spectral_channels",
    "sensor",
    "resolution_gsd",
    "annotation_type",
    "segmentation_classes",
    "crop_weed_distinguishable",
    "background_separate",
    "label_trust",
    "estimated_download_bytes",
    "pipeline_suitability",
    "independent_validation_suitability",
    "category",
    "audit_level",
    "duplicate_of",
    "survey_reference",
    "evidence_url",
    "decision_notes",
    "total_images_count",
    "annotated_images_count",
    "downloaded_extracted_images_count",
    "independent_fields_verified_min",
    "selected_role",
    "pixel_contract_verified",
]
LICENCES = {
    "M001": "CC BY 4.0",
    "M004": "CC BY 4.0",
    "M009": "CC BY 4.0",
    "M014": "CC BY 4.0",
    "M020": "CC BY 4.0",
    "M022": "CC BY 4.0",
    "M002": "CC BY 4.0",
    "M008": "CC BY 4.0",
    "M013": "Archive CC BY-NC-SA4.0;currenthomepage CC BY-SA4.0;scopeunresolved",
    "M015": "CC BY 4.0",
    "M017": "Noncommercial dataset licence; see official LICENCE",
    "M023": "CC BY 4.0",
    "M029": "Research-only author terms",
    "M037": "CC BY-NC-SA 4.0",
    "M038": "CC BY-NC-SA 3.0",
    "M039": "CC BY 4.0",
    "M040": "ETH: In Copyright - Non-Commercial Use Permitted; software BSD scope separate",
    "M041": "CC BY-SA; version unknown",
    "M043": "CC BY-NC 3.0",
    "M045": "Noncommercial use only; author README",
    "M046": "Noncommercial research only; author README",
}
DETAILS = {
    "M001": dict(
        independent_fields_sites="3 reported sites,not all verified pixel-labeled",
        locations="Southern Illinois USA",
        weed_species="waterhemp;Palmer amaranth;other merged weeds",
        acquisition_dates_growth="2024",
        sensor="iPhone13Mini;OAK-D",
        resolution_gsd="unknown",
    ),
    "M002": dict(
        independent_fields_sites="1",
        locations="Cache Valley Utah USA",
        weed_species="Chenopodium album;Amaranthus retroflexus;Setaria viridis",
        acquisition_dates_growth="2025-06-27",
        sensor="Autel EVOII Dual640TV2",
        resolution_gsd="640x640 tiles;approximately0.0048m/px",
        estimated_download_bytes=2395009100,
    ),
    "M008": dict(
        independent_fields_sites="1 physicalfield",
        locations="Potsdam Germany",
        weed_species="amaranth;barnyardgrass;quickweed;other",
        acquisition_dates_growth="2023-05-25;2023-05-30;2023-06-06;2023-06-15",
        sensor="DJI P4Multispectral",
        spectral_channels="R,G,B,RE,NIR",
        resolution_gsd="600x600;0.0025m/px",
        segmentation_classes="soil;maize;4weed groups",
        crop_weed_distinguishable="yes",
        background_separate="yes",
        download_availability="verified payload in local cache",
        audit_level="actual payload verified",
        label_trust="expert source labels;mappingverified;not independently reannotated",
    ),
    "M013": dict(
        independent_fields_sites="public labels:1 field2020;hidden test adds2021field",
        locations="Klein-Altendorf Germany",
        weed_species="6regionalweed species;merged mask",
        acquisition_dates_growth="2020-05-15;2020-05-26;2020-06-05;test2021",
        sensor="PhaseOne iXM100 on DJI M600",
        spectral_channels="R,G,B",
        resolution_gsd="1024x1024;approximately0.001m/px",
        segmentation_classes="background0;crop1;weed2;partialcrop3;partialweed4",
        crop_weed_distinguishable="yes",
        background_separate="yes",
        estimated_download_bytes=7630658167,
        download_availability="verified officialarchive MD5;300selectedtrain image/mask pairs extracted",
        audit_level="selected actual payload verified",
        label_trust="expert dense labels;partials ignored;no inventedlabels",
    ),
    "M014": dict(
        independent_fields_sites="18 visited farms;annotated field provenance unknown",
        locations="North Central Nigeria",
        sensor="digitalcamera;modelunknown",
    ),
    "M015": dict(
        locations="Austria",
        spectral_channels="RGB+depth",
        estimated_download_bytes=10780359401,
        segmentation_classes="18plant/backgroundcategories;exactIDs require payload",
        crop_weed_distinguishable="source reports crop/species labels;mapping not verified",
        background_separate="requires payloadverification",
        download_availability="Zenodo official filemanifest+MD5 confirmed;payloadnotdownloaded",
    ),
    "M016": dict(
        independent_fields_sites="3farms,5sessions",
        locations="Denmark",
        segmentation_classes="Rumex species vs crop/background within manualboxcrops",
        crop_weed_distinguishable="binary Rumex task only",
        background_separate="no separate crop/soil",
        label_trust="340manualboxcrops;generated masks NOT experttruth",
    ),
    "M020": dict(
        independent_fields_sites="one SRMfarm;exactplotsunknown",
        locations="Chengalpattu Tamil Nadu India",
        acquisition_dates_growth="April-May2023",
        sensor="Canon EOS80D",
        resolution_gsd="6000x4000;GSDvaries/unknown",
        segmentation_classes="sorghum;grass; broadleaf;unannotatedscope requiresverification",
        crop_weed_distinguishable="yes sourcepolygons;payloadunverified",
        background_separate="exhaustiveness requiresverification",
    ),
    "M023": dict(
        independent_fields_sites="1 field/flight",
        locations="Greece",
        weed_species="Johnsongrass;purslane;fieldbindweed",
        acquisition_dates_growth="2019",
        sensor="DJI Phantom4Pro",
        resolution_gsd="1280x720;distributedGSDunknown",
        segmentation_classes="nonweed0;3weeds1..3",
        crop_weed_distinguishable="weed/nonweed yes;crop/soil no",
        background_separate="no",
        download_availability="verified localarchive MD5 and all201expertmasks",
        audit_level="actualpayloadverified;previouslyinspectedtest",
        estimated_download_bytes=1198780322,
        label_trust="expert species masks;weedpositiveannotatedsubset",
    ),
    "M038": dict(
        independent_fields_sites="2 fields (NorthScarle;SouthScarle)",
        locations="Lincolnshire UK",
        acquisition_dates_growth="CA17:2017-06-16;ON17:2017-04-11",
        sensor="Teledyne DALSA GenieNano RGB/NIR cameras5cm apart",
        spectral_channels="genuineRGB;separate registeredNIR;NDVI",
        resolution_gsd="CA17:2428x1985;ON17:2419x1986;0.0004m/px",
        segmentation_classes="cropred;weedblue;blacknonvegetation;dualclassmagentaignore",
        crop_weed_distinguishable="yes",
        background_separate="yes",
        label_trust="pixel-corrected expert masks;partialc masks excluded;registrationparallax",
        estimated_download_bytes=585856895,
        download_availability="both officialarchives downloaded;ZIPCRC+localSHA256verified",
        audit_level="actualpayloadverified",
    ),
    "M040": dict(
        official_url="https://doi.org/10.3929/ethz-c-000788571",
        independent_fields_sites="paper3fields;selectedRGB1overlapcomponent,not5maps",
        locations="Rheinbach Germany;SwissSequoia excluded",
        acquisition_dates_growth="2017 campaign",
        sensor="MicaSense RedEdge-M selected",
        spectral_channels="genuine R,G,B;NIR,RE available;Sequoia no blue",
        resolution_gsd="480x360;0.0094..0.0107m/px",
        segmentation_classes="soil;crop;weed;coverageignore",
        crop_weed_distinguishable="yes verifiedannotationpalette",
        background_separate="yes",
        label_trust="known indexedcrop10000bug+invertedcoveragecorrected usingauthorcode",
        estimated_download_bytes=638000000,
        download_availability="verified selectedofficialRedEdgezip;557validRGBtiles",
        audit_level="actualpayloadverified",
    ),
    "M045": dict(
        independent_fields_sites="1 conservative collectioncomponent;exactfarmcountunknown",
        locations="Negotino NorthMacedonia",
        acquisition_dates_growth="February;yeardetailsnotverified",
        sensor="10MP cellphone;modelunknown",
        resolution_gsd="3264x2448;GSDunknown;approximately1mheight",
        segmentation_classes="0soil;1weed;2carrot",
        crop_weed_distinguishable="yes;remapped0soil1crop2weed",
        background_separate="yes",
        label_trust="ExGExR+Otsu then manualcorrection;boundarynoisepossible",
        download_availability="officialGitHub39images+39densemaskspresent",
        audit_level="actualpayloadverified",
    ),
    "M046": dict(
        official_url="https://github.com/cwfid/dataset",
        independent_fields_sites="1 conservative fieldcomponent",
        locations="Germany",
        spectral_channels="R,NIR,R (not genuineRGB)",
        sensor="JAI AD130GE on BoniRob",
        resolution_gsd="1296x966",
        segmentation_classes="expert crop/weed/soil;YAMLpolygons",
        crop_weed_distinguishable="yes fromYAML;colorlegend conflictsinsecondaryliterature",
        background_separate="yes",
        download_availability="officialGitHub60images/masks/annotations acquired;excludedRGB",
        audit_level="actualpayloadspectralaudit",
    ),
    "O005": dict(duplicate_of="M026"),
}


def build():
    root = Path("research/datasets")
    survey = json.loads((root / "survey_entries.json").read_text())
    triage = json.loads((root / "triage.json").read_text())
    checks = {r["entry_id"]: r for r in json.loads((root / "source_checks.json").read_text())}
    rows = []
    for e in survey["entries"]:
        ident = e["entry_id"]
        r = {k: "unknown" for k in FIELDS}
        r.update(triage[ident])
        r.update(
            entry_id=ident,
            official_url=e["dataset_urls"][0] if e["dataset_urls"] else e["paper_url"],
            publication_source=e["citation"],
            download_availability="source metadata only;raw payload not verified",
            audit_level="reference and primarymetadata attempted",
            survey_reference=f"{e['survey_file']}:{e['survey_line']}@{survey['revision']}",
            evidence_url=checks.get(ident, {}).get("url", e["paper_url"]),
            pipeline_suitability=triage[ident]["decision_notes"],
            independent_validation_suitability="not selected;field identities/labelsemantics require verification",
            label_trust="not independentlyaudited;source-reported only",
            duplicate_of="none known",
        )
        cache = Path("data/raw/agriguard_sources/survey") / (ident + ".txt")
        if cache.exists():
            try:
                j = json.loads(cache.read_text())
                r["license"] = j.get("licence", {}).get("short_name", "unknown")
            except (ValueError, AttributeError):
                pass
        r["license"] = LICENCES.get(ident, r["license"])
        r.update(DETAILS.get(ident, {}))
        if r["category"] == "C":
            r["independent_validation_suitability"] = (
                "selected whole-source holdout;see fixed protocol (CoFly legacydiagnostic;LCAS validation;CarrotWeed freshgroundtest)"
            )
        if r["license"] == "unknown":
            r["commercial_restrictions"] = "unknown;no commercialgrant assumed"
            r["redistribution_restrictions"] = "unknown;do not redistribute raw data/weights"
        elif any(
            s.lower() in r["license"].lower()
            for s in ["noncommercial", "non-commercial", "-NC", "Research-only"]
        ):
            r["commercial_restrictions"] = "commercialuse not authorized by inspectedterms"
            r["redistribution_restrictions"] = (
                "keeprawdata/weightslocal;verify exactlicense scope beforedistribution"
            )
        else:
            r["commercial_restrictions"] = "subject to statedlicense;thirdparty exceptionsnotcleared"
            r["redistribution_restrictions"] = (
                "attribution required;ShareAlike where stated;weightslicenseseparatereview"
            )
        # Explicit page errors/shells do not imply confirmed permanent unavailability.
        status = checks.get(ident, {}).get("status", "unknown")
        if status not in ("cached", 200):
            r["decision_notes"] += f" Primarymetadata check: {status}."
        rows.append(r)
    # Expand the entire CURRENT collection. Do not pretend these are the original ten.
    members = json.loads(Path("research/datasets/current_collection.json").read_text())
    known = {
        "DeepWeeds": "M039",
        "RoboWeedMap": "M025",
        "CottonWeedDet12": "M018",
        "LincolnBeet": "M031",
        "Precision Sustainable Ag 2021 OpenCV Competition": "M053",
        "Wild carrot flowers in canola": "M052",
        "Amsinckia in chickpeas": "M047",
        "Brownlow Hill Fireweed": "M048",
        "RadishWheatDataset": "M049",
        "Emerging ryegrass seedlings in a fallow soil": "M050",
    }
    for i, m in enumerate(members):
        r = {k: "unknown" for k in FIELDS}
        r.update(
            entry_id=f"W{i + 1:03d}",
            name=m["name"].strip(),
            official_url="https://weed-ai.sydney.edu.au/datasets/" + m["upload_id"],
            publication_source="Current Weed-AI publiclisting;via surveyM051 aggregate",
            download_availability="publiclistingconfirmed;metadataAPI403;payloadnotverified",
            license="site says contributionsCCBY4.0;per-payloadconditionsunverified",
            commercial_restrictions="verify datasetlicense/thirdpartyrigths beforeuse",
            redistribution_restrictions="no new rawdata redistributions",
            category="E",
            audit_level="listingandmetadataendpointattempt",
            duplicate_of=known.get(m["name"].strip(), "possible mirror,not resolved"),
            survey_reference="M051 currentcollectionexpansion",
            evidence_url="https://weed-ai.sydney.edu.au/api/upload_list/",
            decision_notes="Metadata endpoint403;name is not evidence of masks or independent fields. Addeddate "
            + m["upload_date"],
            pipeline_suitability="not used;unverifiedtask/bands/fields",
            independent_validation_suitability="not established",
            label_trust="unverified",
        )
        rows.append(r)
    numerical = {
        "M008": (156, 156, 156, 1, "training + legacy spatial holdouts", "three-class"),
        "M013": (2872, 2179, 300, 1, "training only", "three-class; partial IDs ignored"),
        "M023": (366, 201, 366, 1, "legacy external diagnostic", "binary weed/nonweed only"),
        "M038": (40, 40, 40, 2, "independent field validation", "three-class"),
        "M040": ("unknown", "unknown", 557, 1, "training only", "three-class with coverage mask"),
        "M045": (39, 39, 39, 1, "fresh ground-level test", "three-class"),
        "M046": (60, 60, 60, 1, "spectral audit; excluded from RGB", "excluded R-NIR-R"),
    }
    numeric_fields = FIELDS[-6:]
    for row in rows:
        row.update(dict(zip(numeric_fields, numerical.get(row["entry_id"], ["unknown"] * 6))))
    rice = {key: "unknown" for key in FIELDS}
    rice.update(
        entry_id="X001",
        name="WeedyRice-RGBMS-DB (outside survey; blocked fallback)",
        official_url="https://data.mendeley.com/datasets/vt4s83pxx6/1",
        publication_source="Nguyen et al. 2025, DOI10.1016/j.dib.2025.112237",
        download_availability="Official file manifest readable; file and archive routes HTTP403; no payload acquired",
        license="CC BY 4.0 in official metadata",
        commercial_restrictions="Subject to CC BY4.0 and any third-party exceptions; not otherwise reviewed",
        redistribution_restrictions="Attribution required; no raw images or coordinates redistributed",
        total_images_scenes="734 RGB with aligned multispectral counterparts, source-reported",
        locations="Mekong Delta Vietnam; no precise coordinates published here",
        crop_species="rice",
        weed_species="weedy rice",
        acquisition_dates_growth="June2024-January2025;three seasons, source-reported",
        modality="UAV RGB+multispectral",
        spectral_channels="genuine RGB plus G,R,RE,NIR",
        sensor="DJI Mavic3 Multispectral",
        resolution_gsd="1280x960 processed; GSD not verified",
        annotation_type="Binary masks from SAM followed by expert correction; payload unverified",
        segmentation_classes="0 nonweed;255 weed in source;not project ignore convention",
        crop_weed_distinguishable="weed/nonweed only; crop and soil not separately labeled",
        background_separate="no separate crop/soil labels",
        label_trust="source reports expert-corrected SAM; not independently audited",
        estimated_download_bytes=5287951115,
        pipeline_suitability="Potential fresh aerial binary test; do not infer masks/alignment without payload",
        independent_validation_suitability="Potential whole-source holdout;field identities require metadata audit",
        category="E",
        audit_level="official metadata and file manifest;download attempted,403",
        duplicate_of="none known",
        survey_reference="outside survey; separately discovered fallback",
        evidence_url="https://pmc.ncbi.nlm.nih.gov/articles/PMC12670920/",
        decision_notes="Not downloaded, trained or evaluated. No rice accuracy claimed.",
        total_images_count=734,
        downloaded_extracted_images_count=0,
        selected_role="blocked fresh aerial test candidate",
        pixel_contract_verified="no;source-reported only",
    )
    rows.append(rice)
    with (root / "dataset_catalog.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts = {
        "survey_entries": 67,
        "main_readme_entries": 53,
        "supplement_entries": 14,
        "explicit_duplicate_entries": 1,
        "current_aggregate_members": len(members),
        "catalog_reference_records": len(rows),
        "outside_survey_fallback_references": 1,
        "note": "Counts are references, not108 independent datasets/farms. Historical10members cannot be reliably reconstructed;mirrorsandcollections overlap. Unknownmetadata never implies nodataexists.",
        "categories_survey": {k: sum(r["category"] == k for r in rows[:67]) for k in "ABCDE"},
        "verified_payload_source_families": [
            "WeedsGalore",
            "WeedMap",
            "CoFly",
            "PhenoBench",
            "LCAS CA17+ON17",
            "Carrot-Weed",
            "CWFID (nonRGBexcluded)",
        ],
        "verified_payload_field_collections": 8,
        "training_source_families": 3,
        "new_supervised_training_source_families": 1,
        "fresh_ground_test_collections": 1,
        "fresh_aerial_test_collections": 0,
    }
    (root / "catalog_summary.json").write_text(json.dumps(counts, indent=2))
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    build()

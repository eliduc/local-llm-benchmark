# -*- coding: utf-8 -*-
"""Vocabulary ("skins") for the synthetic code bases of the long-context code suite.

A skin gives one invented company its words: what is priced, where, in which unit, and which
side topics the filler modules are about. All business RULES (numbers, thresholds, calendars,
rounding, table contents, which function is defective ...) come from the seed in lc_world.py /
lc_filler.py / lc_tasks.py - a skin only supplies names, so that the six tasks do not share
identifiers or wording and a leaked instance can be replaced by regenerating with a new seed.

Every company, product and module name here is invented for this benchmark.
"""

SKINS = {
    "freight": dict(
        project="Harbourline Depot Desk", pkg="harbourline",
        blurb="the pricing and operations rules of a regional pallet and parcel carrier",
        item="consignment", site="depot", site_prefix="D",
        qty_var="weight_kg", qty_unit="kg", qty_word="weight",
        unit="handling_unit", unit_phrase="handling unit", step_choices=(40, 50, 60, 80),
        bands=("light", "medium", "heavy"),
        regions=("coastal", "inland", "highland", "metro", "border", "island"),
        crew="driver", partner="agent", other="vehicle", other_prefix="V", sheet="manifest",
        flows=dict(
            A=dict(key="dispatch", doc="dispatching one consignment from a depot",
                   report="dispatching a consignment of {qty} kg from depot {code} on {day} for account {account}"),
            B=dict(key="storage", doc="storing one consignment at a depot for a period of days",
                   report="storing a consignment of {qty} kg at depot {code} from {first} to {last} for account {account}"),
            C=dict(key="collection", doc="collecting one consignment for a depot, transit cover included",
                   report="collecting a consignment of {qty} kg for depot {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="transfer", doc="transferring one consignment between two depots",
                   offer="direct transfers of consignments between two depots"),
        ),
        topics=("pallet_exchange", "customs_hold", "dock_slot", "cold_chain", "hazmat", "tail_lift",
                "redelivery", "proof_of_delivery", "damage_claim", "fuel_levy", "toll_recovery",
                "trailer_swap", "linehaul", "cross_dock", "yard_move", "seal_check", "weighbridge",
                "waiting_time", "loading_bay", "route_plan", "carrier_scorecard", "pickup_window",
                "label_print", "demurrage", "oversize", "address_correction",
                "return_label", "night_trunk", "pallet_wrap", "bonded_store", "sorting_shift", "export_papers", "signature_release", "depot_audit", "cage_rental", "parcel_locker"),
    ),
    "tanker": dict(
        project="Tidewater Bulk Liquids Ledger", pkg="tidewater",
        blurb="the pricing and operations rules of a bulk-liquid road tanker operator",
        item="load", site="terminal", site_prefix="T",
        qty_var="volume_l", qty_unit="litres", qty_word="volume",
        unit="compartment", unit_phrase="tank compartment", step_choices=(400, 500, 600, 750),
        bands=("small", "standard", "bulk"),
        regions=("estuary", "upland", "plains", "harbour", "frontier", "delta"),
        crew="operator", partner="broker", other="trailer", other_prefix="R", sheet="run_sheet",
        flows=dict(
            A=dict(key="delivery", doc="delivering one load from a terminal",
                   report="delivering a load of {qty} litres from terminal {code} on {day} for account {account}"),
            B=dict(key="tank_hire", doc="keeping one load in hired tanks at a terminal for a period of days",
                   report="keeping a load of {qty} litres in hired tanks at terminal {code} from {first} to {last} "
                          "for account {account}"),
            C=dict(key="pump_out", doc="pumping out one load for a terminal, spill cover included",
                   report="pumping out a load of {qty} litres for terminal {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="interchange", doc="moving one load between two terminals",
                   offer="interchange runs that move a load between two terminals"),
        ),
        topics=("hose_test", "meter_calibration", "vapour_recovery", "tank_cleaning", "heel_disposal",
                "product_grade", "seal_inventory", "spill_kit", "pump_rental", "night_drop", "split_drop",
                "standing_time", "dip_reading", "density_check", "additive_dosing", "gate_pass",
                "driver_passport", "hazard_class", "loading_arm", "residue_claim", "weigh_ticket",
                "valve_service", "temperature_log", "route_permit", "bund_inspection", "sampling_point",
                "flush_cycle", "nitrogen_blanket", "earthing_check", "overfill_probe", "manifold_swap", "heating_coil", "customs_seal", "wash_certificate", "pressure_test", "drain_valve"),
    ),
    "grain": dict(
        project="Fenland Growers Intake Book", pkg="fenland",
        blurb="the pricing and operations rules of a grain storage co-operative",
        item="load", site="silo", site_prefix="S",
        qty_var="mass_t", qty_unit="tonnes", qty_word="mass",
        unit="lot", unit_phrase="handling lot", step_choices=(4, 5, 6, 8),
        bands=("part", "full", "train"),
        regions=("fen", "wold", "marsh", "chalk", "heath", "vale"),
        crew="grader", partner="haulier", other="truck", other_prefix="K", sheet="docket",
        flows=dict(
            A=dict(key="intake", doc="taking in one load at a silo",
                   report="taking in a load of {qty} tonnes at silo {code} on {day} for account {account}"),
            B=dict(key="warehousing", doc="warehousing one load at a silo for a period of days",
                   report="warehousing a load of {qty} tonnes at silo {code} from {first} to {last} "
                          "for account {account}"),
            C=dict(key="outloading", doc="loading out one load from a silo, shrinkage cover included",
                   report="loading out a load of {qty} tonnes from silo {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="resiting", doc="moving one load from one silo to another",
                   offer="resiting, i.e. moving a load from one silo to another"),
        ),
        topics=("moisture_test", "screenings", "protein_bonus", "weighbridge_ticket", "drying_charge",
                "aeration", "pest_inspection", "bin_cleaning", "sample_retention", "pool_payment",
                "levy_deduction", "seed_royalty", "contract_wash", "quality_claim", "harvest_shift",
                "auger_hire", "tarpaulin", "blend_request", "lab_retest", "grower_rebate", "cartage",
                "dust_control", "bunker_cover", "variety_declaration", "late_arrival", "storage_swap",
                "test_weight", "falling_number", "fumigation", "shed_lease", "sieve_check", "moisture_meter", "railhead_slot", "bag_stitching", "segregation", "weigh_scale_audit"),
    ),
    "lab": dict(
        project="Corvid Diagnostics Courier Console", pkg="corvid",
        blurb="the pricing and operations rules of a medical-sample logistics service",
        item="batch", site="lab", site_prefix="L",
        qty_var="sample_count", qty_unit="samples", qty_word="sample count",
        unit="rack", unit_phrase="sample rack", step_choices=(12, 16, 24, 48),
        bands=("minor", "routine", "major"),
        regions=("lakeside", "ridge", "old_town", "riverside", "campus", "airport"),
        crew="courier", partner="referrer", other="freezer", other_prefix="F", sheet="worklist",
        flows=dict(
            A=dict(key="pickup", doc="picking up one batch and bringing it to a lab",
                   report="picking up a batch of {qty} samples for lab {code} on {day} for account {account}"),
            B=dict(key="coldstore", doc="keeping one batch in cold storage at a lab for a period of days",
                   report="keeping a batch of {qty} samples in cold storage at lab {code} from {first} to {last} "
                          "for account {account}"),
            C=dict(key="disposal", doc="disposing of one batch at a lab, liability cover included",
                   report="disposing of a batch of {qty} samples at lab {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="referral", doc="referring one batch from one lab to another",
                   offer="referrals, i.e. sending a batch from one lab on to another lab"),
        ),
        topics=("chain_of_custody", "dry_ice", "biohazard_pack", "urgent_stat", "retest_request",
                "tube_type", "haemolysis_check", "consent_form", "courier_bag", "temperature_excursion",
                "barcode_reprint", "sample_split", "archive_pull", "incident_report", "clinic_round",
                "weekend_rota", "centrifuge_slot", "reagent_lot", "panel_addon", "result_amendment",
                "long_term_archive", "cold_room", "specimen_reject", "transport_tube", "audit_trail",
                "kit_supply",
                "slide_scan", "pooling_run", "courier_tracking", "freezer_alarm", "aliquot_order", "label_stock", "biobank_release", "proficiency_panel", "shipping_manifest", "sample_recall"),
    ),
    "waste": dict(
        project="Greyfell Yard Manager", pkg="greyfell",
        blurb="the pricing and operations rules of a commercial waste haulier",
        item="job", site="yard", site_prefix="Y",
        qty_var="volume_m3", qty_unit="cubic metres", qty_word="volume",
        unit="skip", unit_phrase="skip load", step_choices=(4, 6, 8, 12),
        bands=("minor", "standard", "bulk"),
        regions=("quarry", "docks", "moor", "suburb", "estate", "ringroad"),
        crew="loader", partner="subcontractor", other="container", other_prefix="C", sheet="job_sheet",
        flows=dict(
            A=dict(key="haulage", doc="hauling one job away to a yard",
                   report="hauling a job of {qty} cubic metres to yard {code} on {day} for account {account}"),
            B=dict(key="container_hire", doc="leaving hired containers of one job on site for a period of days",
                   report="hiring containers for a job of {qty} cubic metres from yard {code} from {first} to {last} "
                          "for account {account}"),
            C=dict(key="clearance", doc="clearing one job for a yard, damage cover included",
                   report="clearing a job of {qty} cubic metres for yard {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="reload", doc="reloading one job from one yard to another",
                   offer="reloads, i.e. moving a job from one yard to another yard"),
        ),
        topics=("asbestos_wrap", "weighbridge_fee", "landfill_tax", "permit_check", "tipping_slot",
                "contamination", "wait_and_load", "road_closure", "skip_permit", "overfill", "mattress_fee",
                "tyre_disposal", "green_waste", "rubble_grade", "hazardous_note", "duty_of_care",
                "roll_on_off", "lock_bar", "missed_lift", "bulky_item", "site_induction", "vehicle_wash",
                "baling", "glass_cullet", "pallet_return", "sweep_service",
                "clinical_bag", "fridge_degas", "tanker_empty", "cardboard_bale", "wood_grade", "soil_test", "trade_bin", "confidential_shred", "street_sweep", "compactor_hire"),
    ),
    "hire": dict(
        project="Ashdown Plant Hire Counter", pkg="ashdown",
        blurb="the pricing and operations rules of a scaffolding and site-equipment hire company",
        item="order", site="branch", site_prefix="B",
        qty_var="piece_count", qty_unit="pieces", qty_word="piece count",
        unit="bundle", unit_phrase="strapped bundle", step_choices=(15, 20, 25, 30),
        bands=("hand", "pallet", "lorry"),
        regions=("valley", "coast", "hills", "city", "fringe", "port"),
        crew="fitter", partner="reseller", other="trailer", other_prefix="R", sheet="hire_sheet",
        flows=dict(
            A=dict(key="dropoff", doc="dropping one order off from a branch",
                   report="dropping off an order of {qty} pieces from branch {code} on {day} for account {account}"),
            B=dict(key="onhire", doc="keeping one order on hire from a branch for a period of days",
                   report="keeping an order of {qty} pieces on hire from branch {code} from {first} to {last} "
                          "for account {account}"),
            C=dict(key="recovery", doc="recovering one order to a branch, damage cover included",
                   report="recovering an order of {qty} pieces to branch {code} on {day} for account {account}, "
                          "declared value {value} cents"),
            D=dict(key="crosshire", doc="moving one order from one branch to another",
                   offer="cross-hire moves that take an order from one branch to another"),
        ),
        topics=("damage_waiver", "cleaning_charge", "fuel_top_up", "operator_ticket", "lifting_inspection",
                "off_hire_notice", "lost_item", "late_return", "site_survey", "banksman", "harness_check",
                "tower_tag", "weekend_special", "long_term_rate", "key_deposit", "breakdown_callout",
                "swap_out", "appliance_test", "arrival_window", "accessory_kit", "trade_card",
                "quote_expiry", "yard_count", "service_interval", "permit_to_work", "collection_note",
                "fence_panel", "edge_protection", "hoist_slot", "ladder_check", "generator_fuel", "chute_section", "staircase_tower", "netting", "barrier_hire", "debris_guard"),
    ),
}

# Which skin each task uses is drawn from the seed (lc_tasks.assign_skins); this order is only the pool.
SKIN_ORDER = ("freight", "tanker", "grain", "lab", "waste", "hire")

"""Generate the rewrite-facing symbol inventory: docs/symbol_map.md + CSVs.

Only the *semantic* layer (names that mean something) and the data symbols are
published as files; the 60k structural labels and 6k thunk labels stay in the
registry and are exported to local/ for tooling, not to docs/.
"""

import csv
import json
import os
import sqlite3

DB = r"local\symbols\acu_symbols.sqlite"
DOC = r"docs\symbol_map.md"
CSV_FN = r"docs\references\acu-named-functions.csv"
CSV_SYM = r"docs\references\acu-symbols.csv"
LOCAL_ALL = r"local/symbols/named-functions-all.csv"

# one line per semantic function: what it is, for the rewrite
PURPOSE = {
    "InstantiateGraphicLibFacade": "factory for the renderer facade object; object+0x00 = impl vtable 0x35d4e48, +0x08 = 0x35d4bd8",
    "GetSP": "returns the caller's stack pointer (4-byte body: mov rax,rsp)",
    "GetBP": "returns the caller's base pointer (4-byte body: mov rax,rbp)",
    "GetDataBufferSize": "buffer-sync facade accessor",
    "InitBufferSynchro": "initialises the buffer synchronisation object",
    "ReadData": "buffer-sync read path",
    "WriteData": "buffer-sync write path",
    "acu_gfx_facade_impl_deleting_destructor": "MSVC deleting dtor of the facade implementation; proves it derives from GraphicLibFacade",
    "acu_engine_frame_loop": "engine frame loop; runs BeginFrame -> BeginGraphicFrame -> GraphicFrame -> EndGraphicFrame",
    "acu_task_register_frame_graph": "commits a declared task node into the frame graph",
    "acu_world_build_task_graph": "THE frame-graph root: calls twelve declarators in order, commits once",
    "acu_world_register_component_update_tasks": "declares world-component update nodes (Engine::UpdateWorldComponents*)",
    "acu_world_register_skel_particle_tasks": "declares skeleton post-update and world-particle nodes",
    "acu_anim_register_skeleton_update_tasks": "declares Anim::SkeletonUpdate* nodes + ragdoll leaf",
    "acu_ai_register_pre_ai_tasks": "declares Ai::UpdatePreAI* nodes",
    "acu_ai_register_update_tasks": "declares Ai::UpdateAI* nodes + assassination-spot generation",
    "acu_ai_register_after_update_tasks": "declares Ai::AfterUpdateSetup / Engine::UpdateAfter nodes",
    "acu_ai_register_after_physics_tasks": "declares Ai::AfterPhysicSetup / UpdateAfterPhysics nodes",
    "acu_graphic_register_fx_update_tasks": "declares Graphic::FX* update nodes",
    "acu_engine_register_fight_tasks": "declares the single Engine::FightTask node (150 B)",
    "acu_ui_register_update_tasks": "declares UIUpdate* nodes + IAnimationComponent::UpdateTime",
    "acu_ui_register_after_update_tasks": "declares UIAfterUpdate* nodes + bounding-volume update",
    "acu_ui_register_after_physics_tasks": "declares UIAfterPhysicsUpdate* nodes + Anim::UISkeleton*",
    "acu_view_register_graphic_tasks": "declares the per-view pass nodes (culling, split, reflection, sky, traversal)",
    "acu_anim_exit_state_by_id": "global animation exit-state map: 602 ids -> Exit_* names",
    "acu_anim_character_map_exit_state_name": "character exit-state name map (98 states)",
    "acu_anim_animal_map_exit_state_name": "animal exit-state name map (96 states)",
    "acu_parkour_exit_state_dispatch": "parkour-context exit-state dispatcher (68 states)",
    "acu_ride_exit_state_dispatch": "ride-context exit-state dispatcher (48 states)",
    "acu_swim_exit_state_dispatch": "swim-context exit-state dispatcher (37 states)",
    "acu_ledge_exit_state_dispatch": "ledge-context exit-state dispatcher (32 states)",
    "acu_anim_exit_state_pop_parkour": "pop one entry from the parkour exit-state stack (95 B, slot +0x60)",
    "acu_anim_exit_state_pop_ride": "pop one entry from the ride exit-state stack (slot +0x70)",
    "acu_anim_exit_state_pop_swim": "pop one entry from the swim exit-state stack (slot +0x58)",
    "acu_anim_exit_state_pop_ledge": "pop one entry from the ledge exit-state stack (slot +0x50)",
    "acu_gfx_register_shader_techniques": "shader technique registry: 799 names, 181 registrations, 176 DXBC",
    "acu_profile_build_scope_name_table": "profiler scope table (89 scopes with ARGB colours)",
    "acu_net_encode_message": "network message encoder: 171 <Type>MSG_NetProtocol_ID branches",
    "acu_net_decode_netmessage": "network message decoder: hashes the message name, copies payload with dirty flags",
    "acu_net_register_message_protocols": "protocol registry: 45 message types with per-message callback tables",
    "EResult::GetErrorName": "result-code -> name (67 codes); the self-identifying literal names the method",
    "acu_protocol_userstorage_dispatch_message": "UserStorageProtocol dispatcher (65 methods)",
    "acu_settings_register_defaults": "settings registry: 267 keys with section, ordinal and default",
    "acu_ui_bind_localized_text": "UI text table: 269 literals written into a const struct",
    "acu_telemetry_emit_game_options": "reports every user option by label (brightness, sensitivity, HUD presets)",
    "acu_telemetry_emit_matchmaking_session_stats": "reports session fields (map, world, mission, NAT, match id)",
    "acu_trigger_validate_zone_definition": "validates a trigger/zone definition (ZoneEntities, targets, watches)",
    "acu_audio_decode_speech_frame": "CELP speech decoder (codec identity unproven)",
    "acu_physics_format_world_command": "renders a Havok world command as text (opcode -> verb vocabulary)",
    "acu_physics_register_dynamic_tree_types": "registers 45 hkcdDynamicTree codec/metric/storage descriptors",
    "acu_net_format_winsock_error_text": "Winsock/h_errno code -> text (library unproven)",
    "curl_easy_strerror": "libcurl CURLcode -> text (81 verbatim strings)",
    "Curl_http": "libcurl HTTP request builder",
    "Curl_http_readwrite_headers": "libcurl response header parser",
    "Curl_http_connect": "libcurl CONNECT tunnel",
    "X509_print_ex": "OpenSSL certificate printer",
    "r2i_pci": "OpenSSL proxy-cert-info config parser",
    "X509_verify_cert_error_string": "OpenSSL verify-error -> text",
    "OpenSSL_add_all_ciphers": "OpenSSL cipher/alias registration",
    "sqlite3Pragma": "SQLite PRAGMA implementation (612 blocks)",
}

# Names added by naming batches 5-8 (ACU-RE-0051..0054), which ran after the first
# version of this file. Kept separate so the provenance of the purpose text is clear.
PURPOSE.update({
    "acu_map_parse_world_map_descriptor": "parses the world-map descriptor: root keys maps / districts / zones / icons / unfogged_* (W3)",
    "acu_content_classify_name_tokens": "classifies a content name by prefix chain (SQ01..SQ12, THDLC_, ACDL)",
    "acu_mission_validate_oom_flags": "validates a 25-term mission flag AND over SQ00_M010..BR03_M010",
    "acu_mission_build_oom_state_name": "builds a mission state name from the flag scan",
    "acu_combat_evaluate_attack_property_nodes": "walks attack-property nodes (2 real callers)",
    "acu_combat_action_type_to_name": "combat action enum -> name (NONE/ATTACK/HEAVYATTACK/SHOOT/DODGE/...)",
    "acu_net_build_session_message_data": "builds a session message payload, hashing the message name to an id",
    "acu_net_dispatch_protocol_message": "dispatches 27 message types by hashed id",
    "acu_net_bind_fight_message_slots": "binds the fight-message handler slots",
    "acu_net_bind_gcl_military_trap_message_slots": "binds the GCL military/trap message slots",
    "acu_net_bind_guard_state_message_slots": "binds the guard-state message slots",
    "acu_net_apply_fight_message_fields": "applies fight-message fields to game state",
    "acu_net_pack_npc_state_messages": "packs NPC state messages",
    "acu_ui_build_club_competition_page": "Club competition UI page builder",
    "acu_ui_construct_club_create_screen": "Club create-screen constructor",
    "acu_ui_build_club_notification_table": "Club notification table builder",
    "acu_ui_club_menu_ctor": "Club menu constructor (vtable + member objects)",
    "acu_input_button_binding_token_lookup": "maps a button token (0..29) to its binding string",
    "acu_cheat_build_menu_entries": "cheat menu entries (Ghost mode, Nuke Enemy, ...)",
    "acu_inventory_classify_item_kind": "classifies an item kind by name prefix (Artifact, ...)",
    "acu_rewards_init_name_flag_table": "ACUREWARD01..21 + OOGACUREWARD01..07 -> bitflag table",
    "acu_entity_get_state_label": "returns an entity state label",
    "acu_animation_task_exit_handler": "23-case Exit_* handler for the animation task",
    "acu_anim_exit_stack_pop_f050": "pops one 16-byte entry from the exit stack at ctx+0x50 (count at +0x5A)",
    "acu_anim_exit_stack_pop_f058": "pops one 16-byte entry from the exit stack at ctx+0x58 (count at +0x62)",
    "acu_anim_exit_stack_pop_f060": "pops one 16-byte entry from the exit stack at ctx+0x60 (count at +0x6A)",
    "acu_anim_exit_stack_pop_f070": "pops one 16-byte entry from the exit stack at ctx+0x70 (count at +0x7A)",
    "acu_anim_exit_state_pop_dispatch": "14-case dispatcher into the +0x50 pop",
    "acu_ride_action_exit_state_dispatch": "ride-action exit dispatcher: 30 cases, one shared pop body",
    "acu_lockpick_exit_state_dispatch": "lockpick exit dispatcher: 31 cases, shared pop",
    "acu_ride_melee_exit_state_dispatch": "ride-melee exit dispatcher: 18 cases, shared pop",
    "acu_wall_slope_exit_state_dispatch": "wall/slope exit dispatcher: 20 cases, shared pop",
    "acu_locomotion_exit_state_dispatch": "locomotion exit dispatcher: 17 cases, shared pop",
    "acu_climb_exit_state_dispatch": "climb exit dispatcher (Exit_HumanClimbing, ...)",
    "acu_haystack_exit_state_dispatch": "haystack exit dispatcher: 29 cases, shared pop",
    "acu_airborne_exit_state_dispatch": "airborne exit dispatcher: 19 cases, shared pop",
})

PURPOSE.update({
    "scimitar::GraphicLibFacade::operator=": "assignment operator of the renderer facade interface",
    "scimitar::GraphicLibFacade::GraphicLibFacade": "facade constructor (copy + default folded onto one address)",
    "scimitar::GraphicLibFacade::~GraphicLibFacade": "facade destructor (exported)",
    "scimitar::GraphicLibFacade::virtual_0x00": "facade deleting destructor, vtable slot 0",
    "scimitar::GraphicLibFacade::virtual_0x08": "facade virtual method, vtable slots +0x08 and +0x10",
    "acu_gameflow_exit_state_dispatch": "gameflow exit-state dispatcher",
    "acu_ai_update_world_frame": "AI world-frame update",
    "acu_config_parse_file": "config file parser (key/value -> settings)",
    "acu_graphic_register_world_update_tasks": "declares graphic world-update task nodes",
    "acu_net_dispatch_clans_protocol_request": "dispatches clan-protocol requests",
    "acu_matchmaking_dispatch_method_v1": "matchmaking method dispatcher (v1 methods)",
    "acu_engine_register_modules": "engine module bootstrap: registers the module set",
    "acu_online_build_environment_table": "online environment table (prod/cert/UAT)",
    "acu_stats_register_mission_metrics": "registers mission stat metrics",
    "acu_serialize_describe_actor_state": "emits name-keyed actor-state fields",
    "acu_inventory_write_loadout_fields": "emits ~30 name-keyed loadout fields",
    "acu_net_format_session_states": "formats the session-state array",
    "acu_ulc_catalog_init": "ULC catalog initialiser (vtables + member objects)",
    "acu_online_register_actions_and_rewards": "registers 53 ACUREWARD/PREACUREWARD/ACUACTION ids",
    "acu_upnp_add_port_mapping": "MiniUPnP: add a port mapping",
    "acu_upnp_get_port_mapping_entry": "MiniUPnP: read a port-mapping entry",
    "acu_upnp_log_igd_data": "MiniUPnP: dump IGD data",
    "acu_http_read_response": "HTTP response reader",
    "acu_zlib_inflate_stream": "zlib inflate stream driver (5,790 B)",
    "acu_debug_format_watch_value": "debug watch formatter (type tag 0..30 -> text)",
    "acu_http_request_send": "HTTP request sender (HttpRequest, URL:, DELETE/HEAD/POST)",
    "acu_http_dump_response": "HTTP response dumper",
    "acu_http_uri_components_build": "URI component splitter (Scheme/Netloc/Username/Host/...)",
    "acu_net_errno_format_message": "network errno -> message",
    "acu_mesh_build_vertex_streams": "builds mesh vertex streams from Havok reflection members (W6)",
    "acu_havok_register_hknpworldcinfo_members": "registers hknpWorldCinfo member descriptors (W8)",
    "acu_geometry_report_build_stats": "post-build mesh/container statistics (degenerate triangles, ...)",
    "acu_anim_build_ai_pos_hash_table": "fills crc32(AI_Pos_00..24) -> 25 dwords (W10)",
    "acu_anim_build_ai_rot_hash_table": "fills crc32(AI_Rot_00..24) -> 25 dwords (W10)",
})


def main():
    con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
    q = lambda s: con.execute(s).fetchall()

    semantic = q("select rva, name, confidence, role, subsystem, evidence from function "
                 "where name is not null and name not like 'acu_fpt_%' and name not like 'acu_thunk_%' "
                 "order by rva")
    struct = q("select count(*) from function where name like 'acu_fpt_%'")[0][0]
    thunk = q("select count(*) from function where name like 'acu_thunk_%'")[0][0]
    total = q("select count(*) from function")[0][0]

    # ---- CSVs ----
    os.makedirs(r"docs\references", exist_ok=True)
    with open(CSV_FN, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["rva", "name", "confidence", "role", "subsystem", "purpose", "evidence"])
        for rva, name, conf, role, sub, ev in semantic:
            w.writerow(["%08x" % rva, name, conf, role or "", sub or "",
                        PURPOSE.get(name, ""), ev])
    with open(LOCAL_ALL, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["rva", "name", "confidence", "role", "subsystem", "bucket"])
        for r in q("select rva, name, confidence, role, subsystem, bucket from function "
                   "where name is not null order by rva"):
            w.writerow(["%08x" % r[0], r[1], r[2], r[3] or "", r[4] or "", r[5]])

    symbols = q("select kind, rva, name, alias, confidence, evidence from symbol "
                "where kind in ('vtable','export','slot','import_slot') order by kind, rva")
    with open(CSV_SYM, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["kind", "rva_or_slot", "name", "alias", "confidence", "evidence"])
        for kind, rva, name, alias, conf, ev in symbols:
            w.writerow([kind, "%08x" % rva if rva else "", name or "", alias or "", conf or "", ev])

    # ---- markdown ----
    by_sub = {}
    for rva, name, conf, role, sub, ev in semantic:
        by_sub.setdefault(sub or "library / unclassified", []).append((rva, name, conf, role, ev))
    # derive the sections from the data so no subsystem can be silently dropped
    order = sorted(k for k in by_sub if k.startswith("W"))
    order.append("library / unclassified")
    lines = []
    lines.append("# Symbol map — every recovered function and data symbol the rewrite can use\n")
    lines.append("Generated from `local/symbols/acu_symbols.sqlite`; **do not hand-edit**. "
                 "Regenerate with `py -3 tools/symbols/symbol_map.py`.\n")
    lines.append("| layer | count | what it means |\n|---|---|---|")
    lines.append("| semantic names | **%d** | read and judged; purpose + evidence below |" % len(semantic))
    lines.append("| structural slot labels | %d | `acu_fpt_<table>::virtual_0x<off>` — table membership only (hypothesis) |" % struct)
    lines.append("| thunk labels | %d | `acu_thunk_to_<target>` — body is one jump |" % thunk)
    lines.append("| functions total | %d | |\n" % total)
    lines.append("Machine-readable: [`references/acu-named-functions.csv`](references/acu-named-functions.csv) "
                 "(semantic, with purpose + evidence), [`references/acu-symbols.csv`](references/acu-symbols.csv) "
                 "(vtables, exports, slots), and `local/symbols/named-functions-all.csv` (all layers).\n")
    for sub in order:
        rows = by_sub.get(sub)
        if not rows:
            continue
        title = {"library / unclassified": "Embedded libraries and unclassified"}.get(sub, sub)
        lines.append("## %s\n" % title)
        lines.append("| RVA | name | conf | role | what it is |")
        lines.append("|---|---|---|---|---|")
        for rva, name, conf, role, ev in rows:
            purpose = PURPOSE.get(name) or (ev[:110].replace("|", "/") if ev else "")
            lines.append("| `%08x` | `%s` | %s | %s | %s |"
                         % (rva, name, conf, role or "-", purpose.replace("|", "/")))
        lines.append("")
    lines.append("## Data symbols\n")
    vt = [s for s in symbols if s[0] == "vtable"]
    lines.append("| RVA | vtable | confidence | evidence |\n|---|---|---|---|")
    for kind, rva, name, alias, conf, ev in vt:
        lines.append("| `%08x` | `%s` | %s | %s |" % (rva, name, conf, (ev or "")[:120].replace("|", "/")))
    lines.append("")
    lines.append("Exports: 11 PE exports + 3 vtable slots are in `references/acu-symbols.csv` "
                 "(ACU-RE-0041). Import slots: 18 rows (3 structural stubs + 15 foreign call slots).\n")
    lines.append("## How the rewrite uses this\n")
    lines.append("1. Load `references/acu-named-functions.csv`; `rva` is the IDB address (image base 0). "
                 "Live address = module base + RVA.")
    lines.append("2. Treat `confidence=hypothesis` rows as locators, not knowledge — the 60k structural "
                 "labels and the Winsock formatter are in that class.")
    lines.append("3. The large data sets the rewrite needs are in `references/`: "
                 "`acu-shaders.csv` (901 shaders), `acu-shader-bindings.csv` (material schema), "
                 "`acu-anim-*-states.csv` (602/98/96 state enums), `acu-gfx-technique-names.csv`.")
    lines.append("4. Everything here is evidence-linked: the `evidence` column names the literal, table or "
                 "decompile that justifies the row, and the finding id is in the registry.\n")
    open(DOC, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("semantic", len(semantic), "struct", struct, "thunk", thunk, "symbols", len(symbols))
    print("wrote", DOC, CSV_FN, CSV_SYM, LOCAL_ALL)
    con.close()


if __name__ == "__main__":
    main()

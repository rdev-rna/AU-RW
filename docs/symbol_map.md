# Symbol map — every recovered function and data symbol the rewrite can use

Generated from `local/symbols/acu_symbols.sqlite`; **do not hand-edit**. Regenerate with `py -3 tools/symbols/symbol_map.py`.

| layer | count | what it means |
|---|---|---|
| semantic names | **126** | read and judged; purpose + evidence below |
| structural slot labels | 60208 | `acu_fpt_<table>::virtual_0x<off>` — table membership only (hypothesis) |
| thunk labels | 6266 | `acu_thunk_to_<target>` — body is one jump |
| functions total | 215382 | |

Machine-readable: [`references/acu-named-functions.csv`](references/acu-named-functions.csv) (semantic, with purpose + evidence), [`references/acu-symbols.csv`](references/acu-symbols.csv) (vtables, exports, slots), and `local/symbols/named-functions-all.csv` (all layers).

## W1

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `025108a0` | `acu_serialize_describe_actor_state` | observed | field-descriptor emitter: name -> offset/value/enum-index over one actor state record | emits name-keyed actor-state fields |
| `02510c40` | `acu_inventory_write_loadout_fields` | observed | serializer | emits ~30 name-keyed loadout fields |
| `02771f80` | `acu_debug_format_watch_value` | observed | type-tag -> display string formatter with width cap and ellipsis | debug watch formatter (type tag 0..30 -> text) |

## W10

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `00cc8380` | `acu_anim_animal_map_exit_state_name` | observed | getter | animal exit-state name map (96 states) |
| `012baed0` | `acu_animation_task_exit_handler` | observed | animation task exit handler | 23-case Exit_* handler for the animation task |
| `01372280` | `acu_ride_exit_state_dispatch` | observed | dispatcher | ride-context exit-state dispatcher (48 states) |
| `01372db0` | `acu_ride_action_exit_state_dispatch` | corroborated | dispatcher | ride-action exit dispatcher: 30 cases, one shared pop body |
| `0163a9b0` | `acu_anim_exit_stack_pop_f050` | observed | stack_pop | pops one 16-byte entry from the exit stack at ctx+0x50 (count at +0x5A) |
| `0163aa10` | `acu_anim_exit_stack_pop_f060` | observed | stack_pop | pops one 16-byte entry from the exit stack at ctx+0x60 (count at +0x6A) |
| `0163aa70` | `acu_anim_exit_stack_pop_f058` | observed | stack_pop | pops one 16-byte entry from the exit stack at ctx+0x58 (count at +0x62) |
| `0168cd00` | `acu_anim_exit_state_pop_dispatch` | observed | generic exit-state dispatch: switch on u16 exit id, 14 cases pop the shared exit stack; case 1 also tears down the attached object at ctx+0x10 | 14-case dispatcher into the +0x50 pop |
| `0168cf20` | `acu_lockpick_exit_state_dispatch` | observed | dispatcher | lockpick exit dispatcher: 31 cases, shared pop |
| `0168d330` | `acu_parkour_exit_state_dispatch` | observed | dispatcher | parkour-context exit-state dispatcher (68 states) |
| `0168da20` | `acu_ride_melee_exit_state_dispatch` | hypothesis | dispatcher | ride-melee exit dispatcher: 18 cases, shared pop |
| `0168dcc0` | `acu_swim_exit_state_dispatch` | observed | dispatcher | swim-context exit-state dispatcher (37 states) |
| `0168e0b0` | `acu_wall_slope_exit_state_dispatch` | corroborated | dispatcher | wall/slope exit dispatcher: 20 cases, shared pop |
| `01723de0` | `acu_locomotion_exit_state_dispatch` | corroborated | dispatcher | locomotion exit dispatcher: 17 cases, shared pop |
| `01724070` | `acu_climb_exit_state_dispatch` | corroborated | climbing/ledge exit-state dispatch: same pop shape but passes a per-state literal name into sub_16E2E60 | climb exit dispatcher (Exit_HumanClimbing, ...) |
| `017246c0` | `acu_haystack_exit_state_dispatch` | observed | dispatcher | haystack exit dispatcher: 29 cases, shared pop |
| `01732490` | `acu_anim_exit_stack_pop_f070` | observed | stack_pop | pops one 16-byte entry from the exit stack at ctx+0x70 (count at +0x7A) |
| `01743320` | `acu_anim_character_map_exit_state_name` | observed | getter | character exit-state name map (98 states) |
| `018975c0` | `acu_anim_exit_state_by_id` | observed | dispatcher | global animation exit-state map: 602 ids -> Exit_* names |
| `018c8cf0` | `acu_airborne_exit_state_dispatch` | corroborated | dispatcher | airborne exit dispatcher: 19 cases, shared pop |
| `018f3810` | `acu_ledge_exit_state_dispatch` | observed | dispatcher | ledge-context exit-state dispatcher (32 states) |
| `02da6e20` | `acu_anim_build_ai_pos_hash_table` | observed | initializer | fills crc32(AI_Pos_00..24) -> 25 dwords (W10) |
| `02da6ff0` | `acu_anim_build_ai_rot_hash_table` | observed | initializer | fills crc32(AI_Rot_00..24) -> 25 dwords (W10) |

## W11

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `008d8510` | `acu_input_button_binding_token_lookup` | observed | switch table: gamepad button ordinal -> input binding token string | maps a button token (0..29) to its binding string |
| `00f2acd0` | `acu_entity_get_state_label` | hypothesis | getter | returns an entity state label |

## W12

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `006f9320` | `acu_combat_evaluate_attack_property_nodes` | hypothesis | aggregator over ~20 per-property evaluators for one attack/combo descriptor (12-arg double-valued property calls); walks the attack behaviour's named properties (windup, combo input window, dodge, kill/shoot damage) and evaluates each | walks attack-property nodes (2 real callers) |
| `007029a0` | `acu_combat_action_type_to_name` | observed | formatter (enum to string) | combat action enum -> name (NONE/ATTACK/HEAVYATTACK/SHOOT/DODGE/...) |
| `00f3ae40` | `acu_mission_validate_oom_flags` | observed | predicate | validates a 25-term mission flag AND over SQ00_M010..BR03_M010 |
| `00f53060` | `acu_mission_build_oom_state_name` | hypothesis | getter | builds a mission state name from the flag scan |
| `01e78f70` | `acu_gameflow_exit_state_dispatch` | corroborated | dispatcher | gameflow exit-state dispatcher |
| `02062630` | `acu_ai_update_world_frame` | observed | AI world per-frame update setup: registers named scheduler tasks for path, perception and group managers and installs update callbacks at ctx+0x2A8/ctx+0x2C0 | AI world-frame update |
| `0250e510` | `acu_stats_register_mission_metrics` | observed | registers the named mission/session metric scheme, then binds per-player-slot metric ids | registers mission stat metrics |

## W13

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `0085a4a0` | `acu_ui_build_club_competition_page` | observed | constructor | Club competition UI page builder |
| `008bb040` | `acu_ui_construct_club_create_screen` | observed | constructor of the Club/clan create screen (name+tag entry, CREATE/SAVE, virtual keyboard), sets vtbl and text widgets | Club create-screen constructor |
| `008bbde0` | `acu_ui_build_club_notification_table` | observed | builds the Club notification definition table (per-event id + localised title/body) | Club notification table builder |
| `008bced0` | `acu_ui_club_menu_ctor` | corroborated | constructor | Club menu constructor (vtable + member objects) |
| `00ea52a0` | `acu_cheat_build_menu_entries` | observed | worker | cheat menu entries (Ghost mode, Nuke Enemy, ...) |
| `00f122a0` | `acu_inventory_classify_item_kind` | observed | classifier: unlockable/collectible name -> small integer kind | classifies an item kind by name prefix (Artifact, ...) |
| `00f55410` | `acu_telemetry_emit_game_options` | observed | worker | reports every user option by label (brightness, sensitivity, HUD presets) |
| `0107a770` | `acu_rewards_init_name_flag_table` | corroborated | table_init | ACUREWARD01..21 + OOGACUREWARD01..07 -> bitflag table |
| `01f74bf0` | `acu_ui_bind_localized_text` | corroborated | registry | UI text table: 269 literals written into a const struct |
| `02131200` | `acu_config_parse_file` | observed | text config-file loader/parser: opens the given file, clears the global config block, then walks it line by line splitting on space/equals/tab, classifying each key as int/float/bool with G4_KB/G4_MB/G4_GB unit modifiers and G4_ENABLE/G4_DISABLE tokens, and reporting the parser errors 'Parsing error at line %u' / 'Unknown config name at line %u' / 'Unable to parse ... value at line %u' | config file parser (key/value -> settings) |
| `02699050` | `acu_audio_decode_speech_frame` | hypothesis | worker | CELP speech decoder (codec identity unproven) |

## W14

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `002bf970` | `acu_net_build_session_message_data` | observed | message_data_factory | builds a session message payload, hashing the message name to an id |
| `00311a90` | `acu_net_dispatch_protocol_message` | observed | dispatcher | dispatches 27 message types by hashed id |
| `003857d0` | `acu_net_register_message_protocols` | observed | registry | protocol registry: 45 message types with per-message callback tables |
| `003969e0` | `acu_net_bind_gcl_military_trap_message_slots` | observed | worker | binds the GCL military/trap message slots |
| `004a4580` | `acu_net_bind_fight_message_slots` | corroborated | builds the fight-message slot table: for each *_RFCMSG_NetProtocol_ID literal it fetches that message's global field slot via a 33-byte accessor getter and binds name->slot | binds the fight-message handler slots |
| `0069f200` | `acu_net_encode_message` | observed | dispatcher | network message encoder: 171 <Type>MSG_NetProtocol_ID branches |
| `006e6390` | `acu_net_apply_fight_message_fields` | corroborated | per-message field applier for the NetFightManager RFC family: formats one *_RFC_*MSG_NetProtocol_ID literal, resolves it to a type id, compares against the id in the passed message object, and for the matching type copies every changed field into the destination while setting per-field dirty bytes; a6 selects between two 32-bit variant ids (1722962161 / -1864128589), i.e. the full vs delta encoding of the same message | applies fight-message fields to game state |
| `0071f090` | `acu_net_decode_netmessage` | corroborated | worker | network message decoder: hashes the message name, copies payload with dirty flags |
| `00a51bc0` | `acu_net_bind_guard_state_message_slots` | corroborated | same generator family as 0x4a4580 for the guard-state / detective-migration message group: pairs each *MSG_NetProtocol_ID literal with its message field slot | binds the guard-state message slots |
| `00aa84a0` | `acu_net_pack_npc_state_messages` | observed | worker | packs NPC state messages |
| `0233b1d0` | `acu_net_dispatch_clans_protocol_request` | observed | dispatcher | dispatches clan-protocol requests |
| `02342470` | `acu_matchmaking_dispatch_method_v1` | corroborated | dispatcher | matchmaking method dispatcher (v1 methods) |
| `024a66c0` | `acu_settings_register_defaults` | corroborated | registry | settings registry: 267 keys with section, ordinal and default |
| `024c36f0` | `acu_engine_register_modules` | observed | bootstrap_registrar | engine module bootstrap: registers the module set |
| `024c4c90` | `acu_online_build_environment_table` | observed | worker | online environment table (prod/cert/UAT) |
| `0250f8f0` | `acu_telemetry_emit_matchmaking_session_stats` | observed | worker | reports session fields (map, world, mission, NAT, match id) |
| `02526ee0` | `acu_net_format_session_states` | observed | formatter | formats the session-state array |
| `0252caf0` | `acu_ulc_catalog_init` | observed | constructor | ULC catalog initialiser (vtables + member objects) |
| `02532680` | `acu_online_register_actions_and_rewards` | observed | worker | registers 53 ACUREWARD/PREACUREWARD/ACUACTION ids |
| `025b9730` | `acu_upnp_add_port_mapping` | observed | rpc-client | MiniUPnP: add a port mapping |
| `025b9b90` | `acu_upnp_get_port_mapping_entry` | observed | rpc-client | MiniUPnP: read a port-mapping entry |
| `025ba890` | `acu_upnp_log_igd_data` | observed | logger | MiniUPnP: dump IGD data |
| `025baa20` | `acu_http_read_response` | observed | http-parser | HTTP response reader |
| `026b9520` | `EResult::GetErrorName` | observed | getter | result-code -> name (67 codes); the self-identifying literal names the method |
| `02845890` | `acu_http_request_send` | hypothesis | http request path | HTTP request sender (HttpRequest, URL:, DELETE/HEAD/POST) |
| `02845f80` | `acu_http_dump_response` | observed | debug dump/formatter for an HttpResponse object: emits a '\n---- HttpResponse [BEGIN] ----' banner, the status code dword at object+32, the Header block, the body or '---- Request Body is Empty ----', and the ' [END] ----' trailer into a string buffer owned by the sink argument (sink+16) | HTTP response dumper |
| `0286e580` | `acu_http_uri_components_build` | hypothesis | uri component builder | URI component splitter (Scheme/Netloc/Username/Host/...) |
| `02887740` | `acu_net_errno_format_message` | observed | switch table: socket/errno code -> human message, engine runtime (not gameplay) | network errno -> message |
| `028f1d90` | `acu_protocol_userstorage_dispatch_message` | observed | dispatcher | UserStorageProtocol dispatcher (65 methods) |

## W2

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `025be650` | `acu_zlib_inflate_stream` | observed | decompressor | zlib inflate stream driver (5,790 B) |

## W3

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `00f1ce00` | `acu_map_parse_world_map_descriptor` | observed | resource_deserializer | parses the world-map descriptor: root keys maps / districts / zones / icons / unfogged_* (W3) |
| `00f56da0` | `acu_content_classify_name_tokens` | corroborated | classifier | classifies a content name by prefix chain (SQ01..SQ12, THDLC_, ACDL) |
| `01ce4650` | `acu_engine_frame_loop` | observed | dispatcher | engine frame loop; runs BeginFrame -> BeginGraphicFrame -> GraphicFrame -> EndGraphicFrame |
| `01d5e890` | `acu_ai_register_after_physics_tasks` | observed | registry | declares Ai::AfterPhysicSetup / UpdateAfterPhysics nodes |
| `01d5f630` | `acu_world_register_skel_particle_tasks` | observed | registry | declares skeleton post-update and world-particle nodes |
| `01d605b0` | `acu_ai_register_after_update_tasks` | observed | registry | declares Ai::AfterUpdateSetup / Engine::UpdateAfter nodes |
| `01d60e20` | `acu_engine_register_fight_tasks` | observed | registry | declares the single Engine::FightTask node (150 B) |
| `01d60ec0` | `acu_world_build_task_graph` | corroborated | dispatcher | THE frame-graph root: calls twelve declarators in order, commits once |
| `01d61200` | `acu_ui_register_after_physics_tasks` | observed | registry | declares UIAfterPhysicsUpdate* nodes + Anim::UISkeleton* |
| `01d61820` | `acu_ui_register_after_update_tasks` | observed | registry | declares UIAfterUpdate* nodes + bounding-volume update |
| `01d61f10` | `acu_ui_register_update_tasks` | observed | registry | declares UIUpdate* nodes + IAnimationComponent::UpdateTime |
| `01d62880` | `acu_ai_register_update_tasks` | observed | registry | declares Ai::UpdateAI* nodes + assassination-spot generation |
| `01d63bb0` | `acu_task_register_frame_graph` | observed | registry | commits a declared task node into the frame graph |
| `01d66480` | `acu_world_register_component_update_tasks` | observed | registry | declares world-component update nodes (Engine::UpdateWorldComponents*) |
| `01d66e00` | `acu_ai_register_pre_ai_tasks` | observed | registry | declares Ai::UpdatePreAI* nodes |
| `01d67120` | `acu_anim_register_skeleton_update_tasks` | observed | registry | declares Anim::SkeletonUpdate* nodes + ragdoll leaf |
| `01d67920` | `acu_graphic_register_fx_update_tasks` | observed | registry | declares Graphic::FX* update nodes |
| `021a4a90` | `acu_graphic_register_world_update_tasks` | observed | frame task registrar | declares graphic world-update task nodes |
| `02a3f4f0` | `acu_profile_build_scope_name_table` | observed | registry | profiler scope table (89 scopes with ARGB colours) |

## W4

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `01ecf7b0` | `acu_trigger_validate_zone_definition` | observed | worker | validates a trigger/zone definition (ZoneEntities, targets, watches) |

## W5

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `021a3e10` | `acu_view_register_graphic_tasks` | observed | registry | declares the per-view pass nodes (culling, split, reflection, sky, traversal) |

## W6

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `02a68b00` | `acu_mesh_build_vertex_streams` | corroborated | converter | builds mesh vertex streams from Havok reflection members (W6) |
| `02af5020` | `acu_geometry_report_build_stats` | corroborated | builder | post-build mesh/container statistics (degenerate triangles, ...) |

## W7

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `00005b20` | `GetDataBufferSize` | observed | export | buffer-sync facade accessor |
| `00005b30` | `InitBufferSynchro` | observed | export | initialises the buffer synchronisation object |
| `00005b60` | `ReadData` | observed | export | buffer-sync read path |
| `00005c80` | `WriteData` | observed | export | buffer-sync write path |
| `001b5850` | `scimitar::GraphicLibFacade::operator=` | observed | operator | assignment operator of the renderer facade interface |
| `01cba330` | `scimitar::GraphicLibFacade::GraphicLibFacade` | observed | ctor | facade constructor (copy + default folded onto one address) |
| `01cbbe40` | `scimitar::GraphicLibFacade::~GraphicLibFacade` | observed | dtor | facade destructor (exported) |
| `01cbc660` | `scimitar::GraphicLibFacade::virtual_0x00` | observed | virtual | facade deleting destructor, vtable slot 0 |
| `02131860` | `GetSP` | observed | export | returns the caller's stack pointer (4-byte body: mov rax,rsp) |
| `02131864` | `GetBP` | observed | export | returns the caller's base pointer (4-byte body: mov rax,rbp) |
| `022f8420` | `acu_gfx_register_shader_techniques` | observed | registry | shader technique registry: 799 names, 181 registrations, 176 DXBC |
| `0230b520` | `acu_gfx_facade_impl_deleting_destructor` | corroborated | dtor | MSVC deleting dtor of the facade implementation; proves it derives from GraphicLibFacade |
| `02321720` | `InstantiateGraphicLibFacade` | observed | export | factory for the renderer facade object; object+0x00 = impl vtable 0x35d4e48, +0x08 = 0x35d4bd8 |
| `028f566c` | `scimitar::GraphicLibFacade::virtual_0x08` | observed | virtual | facade virtual method, vtable slots +0x08 and +0x10 |

## W8

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `02a6d430` | `acu_physics_register_dynamic_tree_types` | observed | registry | registers 45 hkcdDynamicTree codec/metric/storage descriptors |
| `02a76fa0` | `acu_havok_register_hknpworldcinfo_members` | corroborated | registers hknpWorldCinfo class-member descriptors (28 entries) through one helper | registers hknpWorldCinfo member descriptors (W8) |
| `02b966a0` | `acu_physics_format_world_command` | observed | worker | renders a Havok world command as text (opcode -> verb vocabulary) |

## Embedded libraries and unclassified

| RVA | name | conf | role | what it is |
|---|---|---|---|---|
| `027e2b00` | `sqlite3Pragma` | corroborated | worker | SQLite PRAGMA implementation (612 blocks) |
| `02c09a20` | `curl_easy_strerror` | observed | getter | libcurl CURLcode -> text (81 verbatim strings) |
| `02c09e30` | `acu_net_format_winsock_error_text` | hypothesis | getter | Winsock/h_errno code -> text (library unproven) |
| `02c189c0` | `Curl_http` | corroborated | worker | libcurl HTTP request builder |
| `02c1b060` | `Curl_http_readwrite_headers` | corroborated | worker | libcurl response header parser |
| `02c20c50` | `X509_print_ex` | corroborated | worker | OpenSSL certificate printer |
| `02c253a0` | `Curl_http_connect` | corroborated | worker | libcurl CONNECT tunnel |
| `02c3adb0` | `X509_verify_cert_error_string` | corroborated | getter | OpenSSL verify-error -> text |
| `02c5f480` | `OpenSSL_add_all_ciphers` | observed | registry | OpenSSL cipher/alias registration |
| `02c92d60` | `r2i_pci` | corroborated | worker | OpenSSL proxy-cert-info config parser |

## Data symbols

| RVA | vtable | confidence | evidence |
|---|---|---|---|
| `030188b0` | `scimitar::GraphicLibFacade::vftable` | corroborated | export ??_7GraphicLibFacade@scimitar@@6B@ @ RVA 0x030188b0 (PE export dir RVA 0x7549148, ACU.exe sha256 748abdc6456397fe |
| `035d4bd8` | `acu_gfx_facade_impl::secondary_table` | corroborated | InstantiateGraphicLibFacade stores &unk_35D4BD8 at object+8; the destructor re-stores it. Three entries (0x2316970, 0x23 |
| `035d4e48` | `acu_gfx_facade_impl::vftable` | corroborated | InstantiateGraphicLibFacade (0x2321720) stores &unk_35D4E48 at object+0; acu_gfx_facade_impl_deleting_destructor (0x230b |

Exports: 11 PE exports + 3 vtable slots are in `references/acu-symbols.csv` (ACU-RE-0041). Import slots: 18 rows (3 structural stubs + 15 foreign call slots).

## How the rewrite uses this

1. Load `references/acu-named-functions.csv`; `rva` is the IDB address (image base 0). Live address = module base + RVA.
2. Treat `confidence=hypothesis` rows as locators, not knowledge — the 60k structural labels and the Winsock formatter are in that class.
3. The large data sets the rewrite needs are in `references/`: `acu-shaders.csv` (901 shaders), `acu-shader-bindings.csv` (material schema), `acu-anim-*-states.csv` (602/98/96 state enums), `acu-gfx-technique-names.csv`.
4. Everything here is evidence-linked: the `evidence` column names the literal, table or decompile that justifies the row, and the finding id is in the registry.


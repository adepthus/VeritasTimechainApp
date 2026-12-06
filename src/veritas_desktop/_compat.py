# -*- coding: utf-8 -*-
"""Single-identity import compatibility layer for legacy top-level module names.

All internal modules live inside trust-bounded ``veritas_desktop.<zone>.*`` packages.
This finder/loader maps historical flat module imports (e.g. ``import veritas_engine``
or ``from notary_widget.controller import ...``) onto the exact canonical module objects
without creating duplicate module instances in ``sys.modules``.
"""
from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import sys
from types import ModuleType
from typing import Dict, Optional, Sequence

LEGACY_MODULE_MAP: Dict[str, str] = {
    # notary zone
    "_veritas_lite_bridge": "veritas_desktop.notary._veritas_lite_bridge",
    "audit_trail": "veritas_desktop.notary.audit_trail",
    "streaming_seal_engine": "veritas_desktop.notary.streaming_seal_engine",
    "timestamp_engine": "veritas_desktop.notary.timestamp_engine",
    "veritas_engine": "veritas_desktop.notary.veritas_engine",
    "veritas_manifest": "veritas_desktop.notary.veritas_manifest",
    "veritas_stream_engine": "veritas_desktop.notary.veritas_stream_engine",
    "wire_format": "veritas_desktop.notary.wire_format",
    # signing zone (high-trust key / PSBT / HWI isolation)
    "airgap_qr": "veritas_desktop.signing.airgap_qr",
    "bip39_engine": "veritas_desktop.signing.bip39_engine",
    "bip47_taproot_payment": "veritas_desktop.signing.bip47_taproot_payment",
    "derivation_paths": "veritas_desktop.signing.derivation_paths",
    "dual_chain_wallet": "veritas_desktop.signing.dual_chain_wallet",
    "duress_lock": "veritas_desktop.signing.duress_lock",
    "entropy_engine": "veritas_desktop.signing.entropy_engine",
    "hwi_engine": "veritas_desktop.signing.hwi_engine",
    "identity_engine": "veritas_desktop.signing.identity_engine",
    "multisig_engine": "veritas_desktop.signing.multisig_engine",
    "sign_and_broadcast": "veritas_desktop.signing.sign_and_broadcast",
    "signature_utils": "veritas_desktop.signing.signature_utils",
    "verify_taproot": "veritas_desktop.signing.verify_taproot",
    "wallet_utxo": "veritas_desktop.signing.wallet_utxo",
    # ai zone (AI integrity bundles & CHECK-V1 adapters)
    "veritas_ai_bundle": "veritas_desktop.ai.veritas_ai_bundle",
    "veritas_ai_receipt": "veritas_desktop.ai.veritas_ai_receipt",
    "veritas_ai_verify": "veritas_desktop.ai.veritas_ai_verify",
    "veritas_check": "veritas_desktop.ai.veritas_check",
    "veritas_iteration_loop": "veritas_desktop.ai.veritas_iteration_loop",
    # network zone (Tor / RPC / Electrum / Nostr / mesh)
    "electrum_client": "veritas_desktop.network.electrum_client",
    "gossip_protocol": "veritas_desktop.network.gossip_protocol",
    "mesh_runtime": "veritas_desktop.network.mesh_runtime",
    "mesh_transport": "veritas_desktop.network.mesh_transport",
    "nip05_engine": "veritas_desktop.network.nip05_engine",
    "node_engine": "veritas_desktop.network.node_engine",
    "nostr_gossip": "veritas_desktop.network.nostr_gossip",
    "peer_discovery": "veritas_desktop.network.peer_discovery",
    "pyblock_quote": "veritas_desktop.network.pyblock_quote",
    "tor_engine": "veritas_desktop.network.tor_engine",
    # ui zone (Qt widgets, dialogs, config, i18n, notary widget)
    "capture_engine": "veritas_desktop.ui.capture_engine",
    "dependency_probe": "veritas_desktop.ui.dependency_probe",
    "dual_chain_wallet_dialog": "veritas_desktop.ui.dual_chain_wallet_dialog",
    "glass_terminal": "veritas_desktop.ui.glass_terminal",
    "i18n_engine": "veritas_desktop.ui.i18n_engine",
    "notary_widget": "veritas_desktop.ui.notary_widget",
    "qt_compat": "veritas_desktop.ui.qt_compat",
    "qt_customizer": "veritas_desktop.ui.qt_customizer",
    "qt_dialogs": "veritas_desktop.ui.qt_dialogs",
    "timechain_app_qt": "veritas_desktop.ui.timechain_app_qt",
    "timechain_config": "veritas_desktop.ui.timechain_config",
    "ui_theme": "veritas_desktop.ui.ui_theme",
    "watermark_ticker": "veritas_desktop.ui.watermark_ticker",
    # workbench zone (optional OpenGL visual workbench & screensaver)
    "audio_reactive": "veritas_desktop.workbench.audio_reactive",
    "block_fx_engine": "veritas_desktop.workbench.block_fx_engine",
    "gel_cyber_presets": "veritas_desktop.workbench.gel_cyber_presets",
    "gel_prism": "veritas_desktop.workbench.gel_prism",
    "gpu_engine": "veritas_desktop.workbench.gpu_engine",
    "screensaver": "veritas_desktop.workbench.screensaver",
    "shader_cache": "veritas_desktop.workbench.shader_cache",
    "shader_presets": "veritas_desktop.workbench.shader_presets",
    "shader_step_budget": "veritas_desktop.workbench.shader_step_budget",
    "shader_visualizer": "veritas_desktop.workbench.shader_visualizer",
    "sound_engine": "veritas_desktop.workbench.sound_engine",
}


def _resolve_canonical_name(fullname: str) -> Optional[str]:
    if fullname in LEGACY_MODULE_MAP:
        return LEGACY_MODULE_MAP[fullname]
    if fullname.startswith("notary_widget."):
        suffix = fullname[len("notary_widget.") :]
        return f"veritas_desktop.ui.notary_widget.{suffix}"
    return None


class _LegacyAliasLoader(importlib.abc.Loader):
    """Loader returning the canonical module object directly (single identity)."""

    def __init__(self, canonical: str) -> None:
        self.canonical = canonical
        self._saved_attrs: Optional[dict] = None

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> ModuleType:
        mod = importlib.import_module(self.canonical)
        self._saved_attrs = {
            "__name__": mod.__dict__.get("__name__"),
            "__package__": mod.__dict__.get("__package__"),
            "__spec__": mod.__dict__.get("__spec__"),
            "__loader__": mod.__dict__.get("__loader__"),
        }
        return mod

    def exec_module(self, module: ModuleType) -> None:
        if self._saved_attrs:
            for key, val in self._saved_attrs.items():
                if val is not None:
                    module.__dict__[key] = val


class _LegacyAliasFinder(importlib.abc.MetaPathFinder):
    """MetaPathFinder resolving legacy flat desktop module names to ``veritas_desktop.*``."""

    def find_spec(
        self,
        fullname: str,
        path: Optional[Sequence[str]] = None,
        target: Optional[ModuleType] = None,
    ) -> Optional[importlib.machinery.ModuleSpec]:
        canonical = _resolve_canonical_name(fullname)
        if canonical is None:
            return None
        # Also handle already-imported canonical module aliases seamlessly
        is_pkg = fullname == "notary_widget"
        try:
            canon_spec = importlib.util.find_spec(canonical)
        except (ImportError, ValueError):
            canon_spec = None
        if canon_spec is None:
            return None
        spec = importlib.util.spec_from_loader(
            fullname,
            _LegacyAliasLoader(canonical),
            origin=canon_spec.origin,
            is_package=is_pkg or canon_spec.submodule_search_locations is not None,
        )
        if spec is not None and canon_spec.submodule_search_locations is not None:
            spec.submodule_search_locations = list(canon_spec.submodule_search_locations)
        return spec


_FINDER_INSTANCE = _LegacyAliasFinder()


def install_legacy_import_aliases() -> None:
    """Install the single-identity meta_path alias finder at the front (idempotent)."""
    if _FINDER_INSTANCE not in sys.meta_path:
        sys.meta_path.insert(0, _FINDER_INSTANCE)

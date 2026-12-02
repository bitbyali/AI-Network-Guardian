import re
from collections.abc import Mapping, Sequence
from typing import Any

from app.models.anomaly_alert import Alert, Anomaly
from app.models.server import Server

_IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_IPV6_RE = re.compile(
    r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b|\b::1\b"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_FQDN_RE = re.compile(
    r"\b([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}\b"
)


def scrub_text(
    text: str,
    *,
    replacement_alias: str,
    forbidden_literals: Sequence[str] = (),
) -> str:
    """
    Strip real server hostnames, slugs, display names, IPv4/IPv6 addresses, emails, and FQDNs
    before any telemetry string crosses an external LLM boundary.
    """
    cleaned = text
    for lit in forbidden_literals:
        token = lit.strip()
        if len(token) >= 3:
            cleaned = re.sub(re.escape(token), replacement_alias, cleaned, flags=re.IGNORECASE)

    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _IPV4_RE.sub("[REDACTED_IP]", cleaned)
    cleaned = _IPV6_RE.sub("[REDACTED_IPV6]", cleaned)
    cleaned = _FQDN_RE.sub(replacement_alias, cleaned)
    return cleaned


def scrub_structure(
    value: Any,
    *,
    replacement_alias: str,
    forbidden_literals: Sequence[str] = (),
) -> Any:
    if isinstance(value, str):
        return scrub_text(
            value,
            replacement_alias=replacement_alias,
            forbidden_literals=forbidden_literals,
        )
    if isinstance(value, Mapping):
        return {
            scrub_text(
                str(k),
                replacement_alias=replacement_alias,
                forbidden_literals=forbidden_literals,
            ): scrub_structure(
                v,
                replacement_alias=replacement_alias,
                forbidden_literals=forbidden_literals,
            )
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [
            scrub_structure(
                item,
                replacement_alias=replacement_alias,
                forbidden_literals=forbidden_literals,
            )
            for item in value
        ]
    return value


def build_anonymized_telemetry_bundle(
    *,
    server: Server,
    latest_metrics: Mapping[str, Any] | None,
    anomalies: Sequence[Anomaly],
    open_alerts: Sequence[Alert],
    extra_untrusted_context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Construct a strictly allowlisted, anonymized JSON bundle for external LLM consumption.
    Replaces real server identifiers (`endpoint_host`, `slug`, `display_name`) with `opaque_alias`
    (`node-xx-NN`) and runs a secondary recursive IP/FQDN/email regex scrubber.
    """
    alias = server.opaque_alias
    forbidden = [server.endpoint_host, server.slug, server.display_name, str(server.id)]

    projected: dict[str, Any] = {
        "node": {
            "alias": alias,
            "region": server.region,
            "vpn_type": server.vpn_type,
            "status": server.status,
        },
        "latest_metrics": dict(latest_metrics) if latest_metrics else None,
        "recent_anomalies": [
            {
                "detected_at": a.detected_at.isoformat(),
                "detector_type": a.detector_type,
                "severity": a.severity,
                "anomaly_score": round(float(a.anomaly_score), 4),
                "reason_codes": list(a.reason_codes),
                "top_features": {
                    feat: vals
                    for feat, vals in sorted(
                        a.feature_attributions.items(),
                        key=lambda kv: float(kv[1].get("weight", 0.0)),
                        reverse=True,
                    )[:5]
                },
            }
            for a in anomalies[:5]
        ],
        "active_alerts": [
            {
                "severity": al.severity,
                "status": al.status,
                "reason_codes": list(al.reason_codes),
                "occurrence_count": al.occurrence_count,
            }
            for al in open_alerts[:5]
        ],
    }

    if extra_untrusted_context:
        projected["additional_telemetry"] = dict(extra_untrusted_context)

    return scrub_structure(
        projected,
        replacement_alias=alias,
        forbidden_literals=forbidden,
    )

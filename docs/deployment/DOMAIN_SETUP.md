# Domain Setup — netzah.tech

## Verified DNS state (2026-12-21)
- Authoritative nameservers: `tech-domains.{earth,mars,mercury,venus}.orderbox-dns.com`.
- Apex A/AAAA: **none** (no existing website at the apex).
- MX: Zoho (`mx.zoho.in`, `mx2.zoho.in`, `mx3.zoho.in`).
- TXT: `v=spf1 include:zoho.in ~all` and Zoho verification record.
- `www.netzah.tech`: no A/CNAME.
- `commander.netzah.tech`: no A/CNAME.

**Preserve all MX, SPF and Zoho verification records. Do not overwrite them.**

## Render cutover (after authorization)
1. Add `netzah.tech` as a custom domain in the Render web service.
2. Copy the exact Render-generated apex A/ALIAS/ANAME and ownership TXT values; do not invent addresses.
3. Add `www` only if Render provides the matching CNAME and configure a canonical redirect to the apex.
4. Set `APP_ORIGIN=https://netzah.tech` with no trailing slash and `PRODUCTION=true`.
5. Wait for TLS issuance, then verify HTTP→HTTPS redirect, certificate validity, secure cookies, login, SSE, uploads and static assets.
6. Record the previous DNS values before changes for rollback.

If Render does not support apex A/ALIAS on the chosen setup, use `commander.netzah.tech` after owner confirmation rather than disturbing existing services.

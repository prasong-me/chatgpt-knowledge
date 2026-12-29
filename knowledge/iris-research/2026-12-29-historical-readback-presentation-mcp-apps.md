# R43 — Historical readback presentation without owner re-execution

This is a local ChatGPT/Dot continuation from the saved R42 bounded output. No new Gemini result was available in this run. Do not attribute these findings to Gemini.

## Data flow

Existing saved bounded readback → presentation-only whitelist projection → text fallback + standalone HTML. This is separate from the source owner, request routing, independent verification, and delivery. No raw checkpoint, receipt identifiers, digests, source excerpts, account details, or new authority are embedded in the view.

[Executable presentation adapter](fixtures/present_readback_r43.py) is an offline Python standard-library module. Run with a previously obtained bounded readback input and a local output folder:

```sh
python present_readback_r43.py INPUT_JSON OUTPUT_DIRECTORY
```

It emits a JSON MCP-result-shaped text fallback and a script-free HTML view. Only explicitly selected status, count, and boolean observations are displayed. The historical observation is labeled as such; it is not a new result, and the adapter does not query or write the owner. Actual local execution consumed the prior saved bounded output, generated both files, compared seven displayed fields against the input, and excluded raw identifying metadata. The populated files remain local; no re-execution of the underlying operation, source replay, independent verifier call, or changed status. The source file is portable; the output depends on the input actually provided.

## Optional MCP Apps host and text fallback

The [MCP Apps official specification](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx) describes extension negotiation via client capability `io.modelcontextprotocol/ui`, a `ui://` resource, `text/html;profile=mcp-app`, tool metadata linking the resource and a host-rendered sandbox. The [official overview](https://modelcontextprotocol.io/extensions/apps/overview) explains separate UI and server-host transport. A standard text result remains necessary for a client without UI support. See also the [official Python SDK Apps example](https://py.sdk.modelcontextprotocol.io/advanced/apps/) for a runnable server/client pair.

The existing R42 endpoint advertised tools only. Therefore this standalone local HTML is **not** a registered MCP resource, actual embedded ChatGPT app, or live host. The existing host can use the plain result without adding UI support; an optional negotiated UI integration could share exactly the same projection while leaving owner and operation unchanged. Populate it with authorized structured result data, not with an owner's raw response or an automatic second tool call.

No production or repository runtime changes, new server, additional credentials, external transfer or deployment were involved. The existing verification status is not promoted by rendering it.

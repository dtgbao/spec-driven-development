# XML & Serialization Hardening

Read this for: XML parsing (DTD/XXE), XSLT transformers, or deserialization of untrusted data.
See also: `input-validation-injection`, `api-web-services`.

Secure parsing and processing of XML and serialized data; prevent XXE, entity expansion, SSRF, DoS, and unsafe deserialization across platforms.

## XML Parser Hardening

- Disable DTDs and external entities by default; reject DOCTYPE declarations.
- Validate strictly against local, trusted XSDs; set explicit limits (size, depth, element counts).
- Sandbox or block resolver access; no network fetches during parsing; monitor for unexpected DNS activity.
- Disabling DTDs protects against XXE and Billion Laughs attacks. If DTDs cannot be disabled, disable external entities using parser-specific methods.
- **Fail closed**: do not continue with a parser that could not be hardened. Abort if any required feature cannot be applied.
- Audit parser use and rejected documents.

### Java

- Java parsers have XXE enabled by default.
- **DocumentBuilderFactory/SAXParserFactory/DOM4J**: set the feature `http://apache.org/xml/features/disallow-doctype-decl` to `true`, and `setXIncludeAware(false)`.
- If DTDs cannot be completely disabled:
  - Set these features to `false`: `http://xml.org/sax/features/external-general-entities`, `http://xml.org/sax/features/external-parameter-entities` and `http://apache.org/xml/features/nonvalidating/load-external-dtd`.
  - Set `XMLConstants.FEATURE_SECURE_PROCESSING` to `true`, `setXIncludeAware(false)` and `setExpandEntityReferences(false)`.
- StAX (`XMLInputFactory`) needs its own settings: set `XMLInputFactory.SUPPORT_DTD` and `XMLInputFactory.IS_SUPPORTING_EXTERNAL_ENTITIES` to `false`.

### .NET

- Create the `XmlReader` with `XmlReaderSettings`: `DtdProcessing = DtdProcessing.Prohibit` and `XmlResolver = null`.

### Python

- Use `defusedxml` in place of the parsers of the standard library.
- With lxml, create the parser with `resolve_entities=False` and `no_network=True`.

## Secure XSLT/Transformer Usage

- Set `ACCESS_EXTERNAL_DTD` and `ACCESS_EXTERNAL_STYLESHEET` to empty; avoid loading remote resources.

## Deserialization Safety

- Never deserialize untrusted native objects. Prefer JSON with schema validation.
- Enforce size/structure limits before parsing. Reject polymorphic types unless strictly allow-listed.
- Language specifics:
  - **PHP**: avoid `unserialize()`; use `json_decode()`.
  - **Python**: avoid `pickle` and unsafe YAML (`yaml.safe_load` only).
  - **Java**: override `ObjectInputStream#resolveClass` to allow-list; avoid enabling default typing in Jackson; use XStream allow-lists.
  - .NET: avoid `BinaryFormatter`; prefer `DataContractSerializer` or `System.Text.Json`; with JSON.NET, keep `TypeNameHandling` at `None` (the default).
- Sign and verify serialized payloads where applicable; log and alert on deserialization failures and anomalies.
- Keep the parser and serialization libraries updated.

## Verify

- Send a document with an external entity, one with a parameter entity, and one with nested entities. The parser refuses each one, reads no file and makes no network request.
- Send a serialized object of a class that is not on the list. The app refuses it, and no code runs.
- Run these tests again after each update of a library.

import CryptoKit
import Foundation

enum SpkiError: Error, Equatable {
    case invalidBase64
    case invalidLength(Int)
    case invalidEd25519SpkiPrefix
    case fixtureMismatch
}

// RFC 8410: DER SubjectPublicKeyInfo, Ed25519 OID 1.3.101.112, no parameters.
private let ed25519SpkiPrefix = Data([0x30, 0x2a, 0x30, 0x05, 0x06, 0x03, 0x2b, 0x65, 0x70, 0x03, 0x21, 0x00])
func loadEd25519PublicKey(spkiBase64: String) throws -> Curve25519.Signing.PublicKey {
    guard let der = Data(base64Encoded: spkiBase64) else { throw SpkiError.invalidBase64 }
    guard der.count == 44 else { throw SpkiError.invalidLength(der.count) }
    guard der.prefix(12) == ed25519SpkiPrefix else { throw SpkiError.invalidEd25519SpkiPrefix }
    return try Curve25519.Signing.PublicKey(rawRepresentation: Data(der.suffix(32)))
}
func dssePae(payloadType: String, payload: Data) -> Data {
    let t = Data(payloadType.utf8)
    var out = Data("DSSEv1 \(t.count) ".utf8)
    out.append(t)
    out.append(Data(" \(payload.count) ".utf8))
    out.append(payload)
    return out
}
// Unexecuted CryptoKit candidate. Source accepts fixture values, not production trust.
func verifyRound17Fixture(payloadType: String, payload: Data, spkiBase64: String, signatureBase64: String) throws -> [String: Bool] {
    let pub = try loadEd25519PublicKey(spkiBase64: spkiBase64)
    guard let sig = Data(base64Encoded: signatureBase64),
          let text = String(data: payload, encoding: .utf8), text.contains("s1") else { throw SpkiError.fixtureMismatch }
    let mutatedPayload = Data(text.replacingOccurrences(of: "s1", with: "s2").utf8)
    return [
        "valid": pub.isValidSignature(sig, for: dssePae(payloadType: payloadType, payload: payload)),
        "payload_mutated": pub.isValidSignature(sig, for: dssePae(payloadType: payloadType, payload: mutatedPayload)),
        "type_mutated": pub.isValidSignature(sig, for: dssePae(payloadType: "application/json", payload: payload)),
    ]
}

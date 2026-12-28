// R21 macOS CLI only. Apple SDK build and execution not observed.
// cc -std=c11 -O2 gzip_strict.c -lz -o gzip_strict
// xcrun swiftc -O VerifyR17WithCShim.swift -o VerifyR17WithCShim
// ./VerifyR17WithCShim ./gzip_strict golden-corpus-r17.json
import Foundation
import CryptoKit

struct Fixture: Decodable {
    struct DSSE: Decodable {
        let payload_type: String
        let raw_bytes: Int
        let pae_bytes: Int
        let public_key_spki_b64: String
        let signature_b64: String
    }
    struct HTTP: Decodable {
        let gzip_representation_b64: String
        let gzip_bytes: Int
        let gzip_repr_and_content_digest: String
        let decoded_artifact_digest: String
    }
    let dsse_ed25519: DSSE
    let http_representation: HTTP
}
enum VerifyError: Error { case usage, encoding, wire, shim, artifact, key, signature }
func digest(_ bytes: Data) -> String {
    "sha-256=:\(Data(SHA256.hash(data: bytes)).base64EncodedString()):"
}
func hex(_ bytes: Data) -> String {
    SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
}
func pae(_ type: String, _ body: Data) -> Data {
    let t = Data(type.utf8)
    var out = Data("DSSEv1 \(t.count) ".utf8)
    out.append(t)
    out.append(Data(" \(body.count) ".utf8))
    out.append(body)
    return out
}
func main() throws {
    let args = CommandLine.arguments
    guard args.count == 3 else { throw VerifyError.usage }
    let f = try JSONDecoder().decode(Fixture.self, from: Data(contentsOf: URL(fileURLWithPath: args[2])))
    guard let coded = Data(base64Encoded: f.http_representation.gzip_representation_b64) else { throw VerifyError.encoding }
    // This CLI fixture is specifically R17's tiny wire member, not a general pipe transport.
    guard coded.count == 81, coded.count == f.http_representation.gzip_bytes,
          digest(coded) == f.http_representation.gzip_repr_and_content_digest else { throw VerifyError.wire }
    let p = Process(), input = Pipe(), output = Pipe()
    p.executableURL = URL(fileURLWithPath: args[1])
    p.standardInput = input
    p.standardOutput = output
    try p.run()
    try input.fileHandleForWriting.write(contentsOf: coded)
    try input.fileHandleForWriting.close()
    let decoded = output.fileHandleForReading.readDataToEndOfFile()
    p.waitUntilExit()
    guard p.terminationStatus == 0 else { throw VerifyError.shim }
    guard decoded.count == f.dsse_ed25519.raw_bytes,
          digest(decoded) == f.http_representation.decoded_artifact_digest else { throw VerifyError.artifact }
    let signed = pae(f.dsse_ed25519.payload_type, decoded)
    let prefix = Data([0x30,0x2a,0x30,0x05,0x06,0x03,0x2b,0x65,0x70,0x03,0x21,0x00])
    guard signed.count == f.dsse_ed25519.pae_bytes,
          let key = Data(base64Encoded: f.dsse_ed25519.public_key_spki_b64),
          key.count == 44, Data(key.prefix(12)) == prefix,
          let sig = Data(base64Encoded: f.dsse_ed25519.signature_b64), sig.count == 64 else { throw VerifyError.key }
    let pub = try Curve25519.Signing.PublicKey(rawRepresentation: Data(key.suffix(32)))
    guard pub.isValidSignature(sig, for: signed) else { throw VerifyError.signature }
    let receipt: [String: Any] = ["schema":"iris.transport-receipt/v1","decoded_bytes":decoded.count,
      "source_wire_digest":digest(coded),"decoded_artifact_sha256":hex(decoded),
      "derived_pae_sha256":hex(signed),"dsse_signature_valid":true,
      "owner_authority":NSNull(),"http_signature_valid":NSNull()]
    let data = try JSONSerialization.data(withJSONObject:receipt,options:[.sortedKeys])
    print(String(decoding:data,as:UTF8.self))
}
try main()

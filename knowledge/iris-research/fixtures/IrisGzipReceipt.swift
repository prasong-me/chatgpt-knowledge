// R23 Apple source candidate, not compiled/executed in Linux.
// macOS CLI: cc -std=c11 -O2 -c iris_gzip_strict.c -o iris_gzip_strict.o
// xcrun swiftc -D IRIS_CLI -import-objc-header iris_gzip_strict.h IrisGzipReceipt.swift iris_gzip_strict.o -lz -o IrisGzipReceipt
// ./IrisGzipReceipt golden-corpus-r17.json
// iOS target: add iris_gzip_strict.c, include header in bridging header, link libz.tbd.
import Foundation
import CryptoKit

struct R17: Decodable {
    struct SignedArtifact: Decodable {
        let payload_type: String
        let raw_bytes: Int
        let pae_bytes: Int
        let public_key_spki_b64: String
        let signature_b64: String
    }
    struct Wire: Decodable {
        let gzip_representation_b64: String
        let gzip_bytes: Int
        let gzip_repr_and_content_digest: String
        let decoded_artifact_digest: String
    }
    let dsse_ed25519: SignedArtifact
    let http_representation: Wire
}
enum IrisReceiptError: Error { case invalidInput, wireMismatch, decodeFailed(UInt32), artifactMismatch, key, signature }
func decodeGzipInProcess(_ coded: Data, cap: Int = 65_536) throws -> Data {
    guard !coded.isEmpty, cap >= 0, cap <= 1_048_576 else { throw IrisReceiptError.invalidInput }
    var output = Data(count: max(1,cap))
    var length = 0
    let n = coded.count
    let status: iris_gz_status_t = coded.withUnsafeBytes { src in
        output.withUnsafeMutableBytes { dst in
            iris_gunzip_strict(src.bindMemory(to: UInt8.self).baseAddress, n,
                dst.bindMemory(to: UInt8.self).baseAddress, cap, &length)
        }
    }
    guard status == IRIS_GZ_OK, length >= 0, length <= cap else {
        throw IrisReceiptError.decodeFailed(UInt32(status.rawValue))
    }
    return Data(output.prefix(length))
}
func rfc9530(_ data: Data) -> String {
    "sha-256=:\(Data(SHA256.hash(data:data)).base64EncodedString()):"
}
func hexDigest(_ data: Data) -> String {
    SHA256.hash(data:data).map {String(format:"%02x",$0)}.joined()
}
func verifyR17InProcess(_ fixtureBytes: Data) throws -> [String:Any] {
    let f = try JSONDecoder().decode(R17.self, from: fixtureBytes)
    guard let wire = Data(base64Encoded:f.http_representation.gzip_representation_b64),
          wire.count == 81, wire.count == f.http_representation.gzip_bytes,
          rfc9530(wire) == f.http_representation.gzip_repr_and_content_digest else {throw IrisReceiptError.wireMismatch}
    let artifact = try decodeGzipInProcess(wire,cap:f.dsse_ed25519.raw_bytes)
    guard artifact.count == f.dsse_ed25519.raw_bytes,
          rfc9530(artifact) == f.http_representation.decoded_artifact_digest else {throw IrisReceiptError.artifactMismatch}
    let type = Data(f.dsse_ed25519.payload_type.utf8)
    var pae = Data("DSSEv1 \(type.count) ".utf8);pae.append(type)
    pae.append(Data(" \(artifact.count) ".utf8));pae.append(artifact)
    let prefix = Data([0x30,0x2a,0x30,0x05,0x06,0x03,0x2b,0x65,0x70,0x03,0x21,0x00])
    guard pae.count == f.dsse_ed25519.pae_bytes,
          let key=Data(base64Encoded:f.dsse_ed25519.public_key_spki_b64),key.count==44,Data(key.prefix(12))==prefix,
          let sig=Data(base64Encoded:f.dsse_ed25519.signature_b64),sig.count==64 else {throw IrisReceiptError.key}
    let pub=try Curve25519.Signing.PublicKey(rawRepresentation:Data(key.suffix(32)))
    guard pub.isValidSignature(sig,for:pae) else {throw IrisReceiptError.signature}
    return ["schema":"iris.transport-receipt/v1","source_wire_bytes":wire.count,
            "source_wire_digest":rfc9530(wire),"decoded_bytes":artifact.count,
            "decoded_artifact_sha256":hexDigest(artifact),"derived_pae_sha256":hexDigest(pae),
            "dsse_signature_valid":true,"owner_authority":NSNull(),"http_signature_valid":NSNull()]
}
#if os(macOS) && IRIS_CLI
let args=CommandLine.arguments
guard args.count==2 else {throw IrisReceiptError.invalidInput}
let receipt=try verifyR17InProcess(Data(contentsOf:URL(fileURLWithPath:args[1])))
let output=try JSONSerialization.data(withJSONObject:receipt,options:[.sortedKeys])
print(String(decoding:output,as:UTF8.self))
#endif

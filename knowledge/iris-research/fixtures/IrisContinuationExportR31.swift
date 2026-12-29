// Source candidate only: requires Apple AppIntents app target. Not built here.
import Foundation
import AppIntents
import UniformTypeIdentifiers
import CryptoKit

struct ExportContinuationR31: AppIntent {
    static var title: LocalizedStringResource = "Export IRIS continuation packet"
    @Parameter(title: "Continuation packet") var packet: IntentFile
    @Parameter(title: "Expected SHA-256 from handoff") var expectedSHA256: String

    func perform() async throws -> some IntentResult & ReturnsValue<IntentFile> {
        let bytes = packet.data
        let digest = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        guard digest == expectedSHA256.lowercased(),
              let json = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
              json["schema"] as? String == "iris-research-ck-continuation-r31",
              json["classification"] as? String == "PUBLIC_LAB_ONLY",
              json["production_scope"] as? Bool == false,
              json["owner_authority"] is NSNull,
              json["native_task_identifier"] is NSNull else {
            throw ExportError.invalidPacket
        }
        // Exact original bytes, no re-encoding and no network or owner mutation.
        return .result(value: IntentFile(data: bytes, filename: "continuation-packet-r31.json", type: .json))
    }
    enum ExportError: Error { case invalidPacket }
}

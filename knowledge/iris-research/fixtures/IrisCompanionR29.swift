import Foundation
import CryptoKit

struct CompanionPacketR29: Decodable {
    struct Output: Decodable {
        let result_id: String
        let stream: String
        let owner_authority: String?
    }
    let schema: String
    let classification: String
    let owner_authority: String?
    let outputs: [Output]
}
enum CompanionErrorR29: Error { case invalidInput }
enum IrisCompanionR29 {
    static func load(packet: Data, association: Data) throws -> CompanionPacketR29 {
        let a = try JSONDecoder().decode(IrisBackgroundAssociationR28.self, from: association)
        let p = try JSONDecoder().decode(CompanionPacketR29.self, from: packet)
        let pin = SHA256.hash(data: packet).map { String(format: "%02x", $0) }.joined()
        guard a.schema == "iris.research.native-task-association/v1",
              a.classification == "PUBLIC_LAB_ONLY", a.task_identifier == nil,
              a.state == "ASSOCIATION_CANDIDATE_NO_NATIVE_TASK", a.owner_authority == nil,
              a.processed_output_sha256 == pin,
              p.schema == "iris.research.downstream-processed/v1",
              p.classification == "PUBLIC_LAB_ONLY", p.owner_authority == nil,
              Set(p.outputs.map(\.result_id)).count == p.outputs.count,
              p.outputs.allSatisfy({ $0.owner_authority == nil }) else {
            throw CompanionErrorR29.invalidInput
        }
        return p
    }
}
// Source-only candidate. On macOS use:
// swiftc -typecheck IrisBackgroundAssociationR28.swift IrisCompanionR29.swift

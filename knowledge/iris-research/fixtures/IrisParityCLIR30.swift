import Foundation
import CryptoKit
struct ExactReaderR29: Decodable {
    struct Result: Decodable {
        struct Entry: Decodable { let entry_hash: String; let scope_id: String }
        let status: String
        let entry: Entry?
    }
    let classification: String
    let remote_owner_authority: String?
    let result: Result
}
@main struct IrisParityCLIR30 {
    static func main() throws {
        guard CommandLine.arguments.count == 4 else { throw CompanionErrorR29.invalidInput }
        let packet = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        let association = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
        let reader = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[3]))
        func digest(_ d: Data) -> String {
            SHA256.hash(data:d).map { String(format:"%02x",$0) }.joined()
        }
        guard digest(packet) == "c5c9390224575a6b7e1c5742c75c19aaad08739e9ab3d58fac9966805e164527",
              digest(association) == "6741336551eae8a5864b887e7c8e3765c8e7a2a753e9d09045eee66e79ad7e36",
              digest(reader) == "6811d875e0bdcc1f0896560b6185eb7d7cb92af0ff3b47434e68b75108b036bd"
        else { throw CompanionErrorR29.invalidInput }
        let p = try IrisCompanionR29.load(packet:packet, association:association)
        let a = try JSONDecoder().decode(IrisBackgroundAssociationR28.self, from:association)
        let r = try JSONDecoder().decode(ExactReaderR29.self, from:reader)
        guard r.classification == "PUBLIC_LAB_ONLY", r.remote_owner_authority == nil,
              p.outputs.count == 6, a.task_identifier == nil,
              let entry = r.result.entry else { throw CompanionErrorR29.invalidInput }
        let output: [String: Any] = ["classification":"PUBLIC_LAB_ONLY",
            "stream_count":p.outputs.count, "delivery_id":a.delivery_id, "task_identifier":NSNull(),
            "independent_owner_lookup_status":r.result.status, "independent_owner_entry_hash":entry.entry_hash,
            "native_transport_executed":false, "owner_authority":NSNull()]
        let encoded = try JSONSerialization.data(withJSONObject:output,options:[.sortedKeys,.prettyPrinted])
        print(String(decoding:encoded,as:UTF8.self))
    }
}

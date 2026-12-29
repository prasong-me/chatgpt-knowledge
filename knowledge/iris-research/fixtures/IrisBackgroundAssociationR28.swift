import Foundation
// Typed source contract; no native task or endpoint is created in the lab.
struct IrisBackgroundAssociationR28: Codable, Equatable {
    let schema: String
    let classification: String
    let session_identifier: String
    let task_identifier: Int?
    let delivery_id: String
    let input_downstream_sha256: String
    let processed_output_sha256: String
    let recipient_receipt_sha256: String
    let byte_count: Int
    let state: String
    let owner_authority: String?
    func matches(session: String, task: Int, delivery: String) -> Bool {
        return session_identifier == session && task_identifier == task && delivery_id == delivery
    }
}
// On native creation, persist real task identity before resume. Do not treat
// completion callback, force quit, or no matching task as remote confirmation.

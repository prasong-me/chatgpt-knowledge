import Foundation

// Source contract only; Apple runtime validation remains unexecuted.
struct DeliveryObservationR27: Codable, Equatable {
    enum State: String, Codable {
        case pending = "PERSISTED_ACK_UNKNOWN"
        case localReadback = "LOCAL_DELIVERY_CONFIRMED_BY_BOUND_READBACK"
    }
    let schema: String
    let classification: String
    let delivery_id: String
    let input_downstream_sha256: String
    let recipient: String
    let byte_count: Int
    let state: State
    let recipient_receipt_sha256: String?
    let owner_authority: String?
    let snapshot_task_key: String?
}
// Production task binding needs a stable URLSession identifier plus a
// persisted delivery ID / task association and actual owner receipt contract.
// A successful delegate callback alone is not equivalent to owner readback.

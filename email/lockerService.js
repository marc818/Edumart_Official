
const RETRIEVAL_FAILURES = Object.freeze({
  INVALID_QR: "INVALID_QR",
  ORDER_NOT_FOUND: "ORDER_NOT_FOUND",
  BUYER_MISMATCH: "BUYER_MISMATCH",
  EXPIRED_QR: "EXPIRED_QR",
  ALREADY_USED: "ALREADY_USED",
  LOCKER_MISMATCH: "LOCKER_MISMATCH",
  PAYMENT_NOT_VERIFIED: "PAYMENT_NOT_VERIFIED",
});

function normalize(value) {
  return String(value ?? "").trim().toLowerCase();
}

function lockerState(order, now = new Date(), holdMinutes = 60) {
  if (!order || order.testCleanupReleased === true) return null;

  if (
    order.claimed ||
    order.retrievalStatus === "USED" ||
    order.claimStatus === "CLAIMED"
  ) {
    return null;
  }

  if (order.paymentStatus === "PAID") {
    return "OCCUPIED";
  }

  if (order.paymentStatus !== "PENDING") {
    return null;
  }

  const createdAt = new Date(order.createdAt).getTime();

  if (!Number.isFinite(createdAt)) return null;

  const holdDuration = Number(holdMinutes) * 60 * 1000;
  const holdExpiresAt = createdAt + holdDuration;

  if (now.getTime() >= holdExpiresAt) return null;

  return "RESERVED";
}

function validateRetrieval(order, request, now = new Date()) {
  if (!order) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.ORDER_NOT_FOUND
    };
  }

  // Test orders closed during cleanup cannot be retrieved.
  if (order.testCleanupReleased === true) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.ALREADY_USED
    };
  }

  if (!request?.claimToken || request.claimToken !== order.claimToken) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.INVALID_QR
    };
  }

  if (order.paymentStatus !== "PAID") {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.PAYMENT_NOT_VERIFIED
    };
  }

  if (!order.qrExpiresAt) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.EXPIRED_QR
    };
  }

  const expirationTime = new Date(order.qrExpiresAt).getTime();

  if (
    !Number.isFinite(expirationTime) ||
    expirationTime <= now.getTime()
  ) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.EXPIRED_QR
    };
  }

  if (order.claimed || order.retrievalStatus === "USED") {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.ALREADY_USED
    };
  }

  if (request.orderId && request.orderId !== order.orderId) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.INVALID_QR
    };
  }

  if (
    request.buyerEmail &&
    normalize(request.buyerEmail) !== normalize(order.customerEmail)
  ) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.BUYER_MISMATCH
    };
  }

  if (request.lockerId && request.lockerId !== order.lockerId) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.LOCKER_MISMATCH
    };
  }

  if (!order.lockerId) {
    return {
      valid: false,
      code: RETRIEVAL_FAILURES.LOCKER_MISMATCH
    };
  }

  return { valid: true, code: null };
}

function consumeRetrieval(order, request, now = new Date()) {
  const validation = validateRetrieval(order, request, now);

  if (!validation.valid) return validation;

  order.claimed = true;
  order.claimStatus = "CLAIMED";
  order.retrievalStatus = "USED";
  order.retrievedAt = now.toISOString();
  order.lockerOpenedAt = now.toISOString();

  return {
    valid: true,
    code: null,
    orderId: order.orderId,
    lockerId: order.lockerId,
    retrievedAt: order.retrievedAt
  };
}

module.exports = {
  lockerState,
  validateRetrieval,
  consumeRetrieval,
  RETRIEVAL_FAILURES
};

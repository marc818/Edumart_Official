
require("dotenv").config();

const {
  getOrder,
  updateOrder
} = require("./orderStore");

const {
  makeReceiptQR
} = require("./receiptService");

const {
  sendReceiptEmail
} = require("./emailService");

const ORDER_ID = "ORDER-1796744047624-1dfa9bf9";

async function resendReceipt() {
  try {
    // Retrieve the existing order.
    const order = getOrder(ORDER_ID);

    if (!order) {
      throw new Error("Order not found.");
    }

    // Safety checks: do not resend unpaid or incomplete orders.
    if (order.paymentStatus !== "PAID") {
      throw new Error("Order is not marked as PAID.");
    }

    if (!order.receiptNumber || !order.claimToken) {
      throw new Error("Existing receipt or claim token is missing.");
    }

    if (!order.customerEmail) {
      throw new Error("Buyer email address is missing.");
    }

    if (
      order.qrExpiresAt &&
      new Date(order.qrExpiresAt).getTime() <= Date.now()
    ) {
      throw new Error("The existing QR claim token has expired.");
    }

    console.log("Existing paid order verified.");
    console.log("Receipt:", order.receiptNumber);
    console.log("Buyer:", order.customerEmail);

    // Reuse the ORIGINAL claim token.
    const { qrUrl, qrBuffer } = await makeReceiptQR(
      ORDER_ID,
      order.claimToken
    );

    // Send the existing receipt with its QR attachment.
    const info = await sendReceiptEmail(
      { ...order, qrUrl },
      qrBuffer
    );

    // Update email status only. Do not change payment or locker data.
    updateOrder(ORDER_ID, {
      qrUrl,
      emailSent: true,
      emailMessageId: info.messageId,
      emailError: null,
      emailSentAt: new Date().toISOString()
    });

    console.log("SUCCESS: Existing receipt email sent.");
    console.log("Recipient:", order.customerEmail);
    console.log("QR URL:", qrUrl);

  } catch (error) {
    console.error("Receipt resend failed:", error.message);

    try {
      updateOrder(ORDER_ID, {
        emailSent: false,
        emailError: error.message
      });
    } catch (updateError) {
      console.error("Could not save email error:", updateError.message);
    }

    process.exitCode = 1;
  }
}

resendReceipt();

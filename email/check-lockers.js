
require("dotenv").config();

const fs = require("fs");
const { lockerState } = require("./lockerService");

const db = JSON.parse(
  fs.readFileSync("./orders.json", "utf8")
);

const count = Number(process.env.LOCKER_COUNT || 10);
const hold = Number(process.env.LOCKER_HOLD_MINUTES || 60);
const now = new Date();

for (let i = 1; i <= count; i++) {
  const id = `LOCKER-${String(i).padStart(3, "0")}`;

  const orders = Object.values(db.orders).filter(
    order => order.lockerId === id
  );

  const active = orders.filter(
    order => lockerState(order, now, hold)
  );

  console.log(`\n${id}`);

  if (active.length === 0) {
    console.log("AVAILABLE");
    continue;
  }

  active.forEach(order => {
    console.log({
      orderId: order.orderId,
      paymentStatus: order.paymentStatus,
      lockerState: lockerState(order, now, hold),
      expiredQR: order.qrExpiresAt
        ? new Date(order.qrExpiresAt) <= now
        : null
    });
  });
}


const fs = require("fs");
const path = require("path");
const { lockerState } = require("./lockerService");

const file = path.join(__dirname, "orders.json");

if (!fs.existsSync(file)) {
  throw new Error("orders.json was not found.");
}

const db = JSON.parse(fs.readFileSync(file, "utf8"));
const now = new Date();
const lockerCount = Number(process.env.LOCKER_COUNT || 10);
const holdMinutes = Number(process.env.LOCKER_HOLD_MINUTES || 60);

const physicalLockers = new Set(
  Array.from(
    { length: lockerCount },
    (_, i) => `LOCKER-${String(i + 1).padStart(3, "0")}`
  )
);

// Back up the original order history before changing anything.
const backup = path.join(
  __dirname,
  `orders.backup-before-test-cleanup-${Date.now()}.json`
);

fs.copyFileSync(file, backup);

const released = [];

for (const order of Object.values(db.orders)) {
  if (
    physicalLockers.has(order.lockerId) &&
    lockerState(order, now, holdMinutes)
  ) {
    order.testCleanupReleased = true;
    order.testCleanupReleasedAt = now.toISOString();

    released.push({
      orderId: order.orderId,
      lockerId: order.lockerId,
      paymentStatus: order.paymentStatus
    });
  }
}

if (released.length > 0) {
  fs.writeFileSync(file, JSON.stringify(db, null, 2));
}

console.log("\nTEST CLEANUP COMPLETE");
console.log("Backup:", backup);
console.log("Orders released:", released.length);
console.table(released);

// MongoDB Atlas shell / mongosh example
db.decisionLogs.find({
  "decisionLog.handoffRequired": true,
}).sort({
  createdAt: -1,
});


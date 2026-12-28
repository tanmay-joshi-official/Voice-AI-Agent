// MongoDB Atlas shell / mongosh example
db.callDocuments.find({
  "decisionLog.handoffRequired": true,
}).sort({
  createdAt: -1,
});


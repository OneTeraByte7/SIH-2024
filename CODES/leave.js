const express = require('express');
const bodyParser = require('body-parser');
const { MongoClient } = require('mongodb');

const app = express();
const port = 3000;

// MongoDB client setup
const url = 'mongodb://localhost:27017';
const client = new MongoClient(url);
const dbName = 'leave_db';

let db, leaveApplications;

client.connect().then(() => {
  console.log('Connected successfully to MongoDB server');
  db = client.db(dbName);
  leaveApplications = db.collection('leave_applications');
}).catch(err => console.error(err));

// CSS for dark theme
const styles = `
body {
  background-color: #121212;
  color: #e0e0e0;
  font-family: Arial, sans-serif;
}
.container {
  max-width: 500px;
  margin: 50px auto;
  padding: 20px;
  background-color: #1e1e1e;
  border-radius: 8px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
}
form input, form select, form textarea {
  width: 100%;
  padding: 10px;
  margin: 10px 0;
  background-color: #333;
  border: 1px solid #444;
  color: #e0e0e0;
  border-radius: 4px;
}
button {
  background-color: #00c853;
  border: none;
  color: white;
  padding: 10px 20px;
  cursor: pointer;
  border-radius: 4px;
  font-size: 16px;
  margin: 10px 0;
  width: 100%;
  display: block;
  text-align: center;
}
.success-message {
  color: #00c853;
  text-align: center;
  margin-top: 20px;
}
`;

// HTML template
const template = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Apply for Leave</title>
  <style>{{styles}}</style>
</head>
<body>
  <div class="container">
    <h2>Apply for Leave</h2>
    <form action="/apply_leave" method="post">
      <label for="employee_id">Employee ID:</label>
      <input type="text" id="employee_id" name="employee_id" required>
      <label for="name">Name:</label>
      <input type="text" id="name" name="name" required>
      <label for="email">Email:</label>
      <input type="email" id="email" name="email" required>
      <label for="start_date">Start Date:</label>
      <input type="date" id="start_date" name="start_date" required>
      <label for="end_date">End Date:</label>
      <input type="date" id="end_date" name="end_date" required>
      <label for="reason">Reason:</label>
      <textarea id="reason" name="reason" rows="4" required></textarea>
      <button type="submit">Submit</button>
    </form>
    {{#if message}}
    <p class="success-message">{{message}}</p>
    {{/if}}
  </div>
</body>
</html>
`;

// Middleware
app.use(bodyParser.urlencoded({ extended: true }));
app.use(bodyParser.json());

// Routes
app.get('/', (req, res) => {
  res.send(template.replace('{{styles}}', styles).replace('{{message}}', ''));
});

app.post('/apply_leave', (req, res) => {
  const { employee_id, name, email, start_date, end_date, reason } = req.body;

  const leaveApplication = {
    employee_id,
    name,
    email,
    start_date,
    end_date,
    reason,
    status: 'Pending',
  };

  leaveApplications.insertOne(leaveApplication)
    .then(() => {
      res.send(template.replace('{{styles}}', styles).replace('{{message}}', 'Leave Application Submitted Successfully!!'));
    })
    .catch((err) => {
      console.error(err);
      res.status(500).send('Error submitting leave application');
    });
});

app.get('/view_leave_applications', (req, res) => {
  leaveApplications.find({}, { projection: { _id: 0 } }).toArray()
    .then((applications) => {
      res.json(applications);
    })
    .catch((err) => {
      console.error(err);
      res.status(500).send('Error fetching leave applications');
    });
});

app.listen(port, () => {
  console.log(`Server running at http://localhost:${port}/`);
});

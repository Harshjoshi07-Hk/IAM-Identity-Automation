const express = require('express');
const session = require('express-session');
const msal = require('@azure/msal-node');
const fs = require('fs');
const path = require('path'); // NEW: For absolute paths

const app = express();

// Define the EXACT path to your database file
const DB_PATH = path.join(__dirname, 'hr_database.json');

require('dotenv').config(); // Ensure this is at the very top

const msalConfig = {
    auth: {
        clientId: process.env.AZURE_CLIENT_ID, 
        authority: `https://login.microsoftonline.com/${process.env.AZURE_TENANT_ID}`,
        clientSecret: process.env.AZURE_CLIENT_SECRET, 
    }
}; // <--- Make sure this semicolon is here

const pca = new msal.ConfidentialClientApplication(msalConfig);
app.use(session({ secret: 'iam-secret', resave: false, saveUninitialized: true }));

app.get('/login', (req, res) => {
    const authCodeUrlParameters = {
        scopes: ["user.read"],
        redirectUri: "http://localhost:3000/redirect",
    };
    pca.getAuthCodeUrl(authCodeUrlParameters).then((url) => res.redirect(url));
});

app.get('/redirect', async (req, res) => {
    const tokenRequest = {
        code: req.query.code,
        scopes: ["user.read"],
        redirectUri: "http://localhost:3000/redirect",
    };

    try {
        const response = await pca.acquireTokenByCode(tokenRequest);
        const emailFromToken = response.idTokenClaims.preferred_username;
        const nameFromToken = response.idTokenClaims.name;
        const userGroups = response.idTokenClaims.groups || [];

        console.log("Saving data to:", DB_PATH); // This will show you exactly WHERE the file is

        // 1. Load the file using the Absolute Path
        let hrData = [];
        if (fs.existsSync(DB_PATH)) {
            const fileContent = fs.readFileSync(DB_PATH, 'utf8');
            hrData = JSON.parse(fileContent);
        }

        // 2. Provision or Update
        let employee = hrData.find(e => e.email === emailFromToken);
        if (!employee) {
            employee = { email: emailFromToken, name: nameFromToken, role: "Staff" };
            hrData.push(employee);
        }

        // 3. Update Role via Group ID
        if (userGroups.includes('8906dd6b-20d1-4a7d-883e-1552ab40197e')) {
            employee.role = "Global HR Admin";
        }

        // 4. Force Write to Disk
        fs.writeFileSync(DB_PATH, JSON.stringify(hrData, null, 2), 'utf8');
        
        console.log("Successfully wrote user to JSON!");

        res.send(`<h1>JIT Provisioning Done</h1><p>Check the file at: ${DB_PATH}</p>`);

    } catch (error) {
        console.error(error);
        res.status(500).send(error.message);
    }
});

app.listen(3000, () => console.log('App running on http://localhost:3000/login'));
#!/usr/bin/env node

/**
 * Email Summarizer using Nodemailer IMAP
 */

const nodemailer = require('nodemailer');
require('dotenv').config();

const accounts = [
  {
    email: process.env.GMAIL_1_EMAIL,
    password: process.env.GMAIL_1_APP_PASSWORD,
  },
  {
    email: process.env.GMAIL_2_EMAIL,
    password: process.env.GMAIL_2_APP_PASSWORD,
  },
];

async function fetchEmails(account) {
  try {
    console.log(`Connecting to ${account.email}...`);
    
    const transporter = nodemailer.createTransport({
      host: 'imap.gmail.com',
      port: 993,
      secure: true,
      auth: {
        user: account.email,
        pass: account.password,
      },
    });

    // Test connection
    await transporter.verify();
    console.log(`✓ Connected to ${account.email}`);

    return transporter;
  } catch (err) {
    console.error(`✗ Error connecting to ${account.email}:`, err.message);
    throw err;
  }
}

async function main() {
  try {
    for (const account of accounts) {
      const transporter = await fetchEmails(account);
      console.log(`Account ${account.email} verified successfully!`);
    }
    
    console.log('\n✓ All accounts connected!');
    process.exit(0);
  } catch (err) {
    console.error('Failed:', err.message);
    process.exit(1);
  }
}

main();

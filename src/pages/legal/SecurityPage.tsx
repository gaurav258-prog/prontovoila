import LegalLayout, { Section } from './LegalLayout';

export default function SecurityPage() {
  return (
    <LegalLayout title="Security" updated="9 December 2026">
      <Section title="What is in place now">
        <ul>
          <li><strong>Passwords</strong> are stored only as Argon2id hashes. Passwords must be at least 12 characters.</li>
          <li><strong>Sessions</strong> are kept on the server. Only a hash of the session token is stored. Sessions expire after 7 days and sign-out ends them at once.</li>
          <li><strong>Encrypted values:</strong> what you type into forms is encrypted with AES-256-GCM before it is stored.</li>
          <li><strong>Limits on guessing:</strong> after 10 failed sign-in attempts for one email address within 15 minutes, further attempts are refused for that window.</li>
          <li><strong>Protection against forged requests:</strong> every change you make must carry a token that a request from another website cannot read.</li>
          <li><strong>Activity record:</strong> account actions are written to a log. The database is set up so the application cannot edit or delete entries. The application still connects with the owner login, so this protection is not fully in force until the separate database login is in place (see below).</li>
          <li><strong>Uploads:</strong> files are limited to 20 MB. Reading a file's fields happens in a separate process with a time limit, so an unusual file cannot hold up the whole service.</li>
          <li><strong>Secrets</strong> such as the encryption key are read from the environment and are never stored in the source code.</li>
        </ul>
      </Section>

      <Section title="Before launch">
        <p>These are not yet in place and will be before ProntoVoilà holds real personal data:</p>
        <ul>
          <li>Hosting with HTTPS (TLS) on every page, and a size limit on uploads at the proxy.</li>
          <li>A separate, password-protected database login for the application.</li>
          <li>Private storage for uploaded files.</li>
          <li>Backups, with a tested restore.</li>
          <li>An independent security review.</li>
        </ul>
      </Section>

      <Section title="Reporting a security problem">
        <p>Email [security contact email, to be confirmed]. Please do not test the service against accounts you do not own.</p>
      </Section>
    </LegalLayout>
  );
}

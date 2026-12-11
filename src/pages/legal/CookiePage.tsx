import LegalLayout, { Section } from './LegalLayout';

export default function CookiePage() {
  return (
    <LegalLayout title="Cookie notice" updated="9 December 2026">
      <Section title="Cookies we use">
        <p>We use only cookies the service needs to work. They do not need your consent under the ePrivacy rules.</p>
        <ul>
          <li>
            <strong>pv_session</strong>: keeps you signed in. Stored as HttpOnly, Secure and SameSite=Strict. Lasts 7 days
            or until you sign out.
          </li>
          <li>
            <strong>csrftoken</strong>: protects your account against forged requests made from another site. Stored as Secure
            and SameSite=Strict. It is not HttpOnly because the page reads it to send the protection token. Lasts one year
            (Django's default).
          </li>
        </ul>
      </Section>

      <Section title="What we do not use">
        <p>We do not use analytics, advertising or tracking cookies, and we do not store personal data in your browser's local or session storage.</p>
      </Section>

      <Section title="Managing cookies">
        <p>You can delete cookies in your browser settings. If you delete pv_session you will be signed out. The service will not work without these two cookies.</p>
      </Section>
    </LegalLayout>
  );
}

# Launch checklist

Review date: 2026-12-08. Scope: current local application, static GitHub Pages source, package metadata and repository. This is a practical engineering review, not a legal opinion or accessibility certification.

| Item | Current implementation / follow-up |
| --- | --- |
| 1. Privacy policy | Published in policies.html source; disclose local processing and hosting logs. |
| 2. Terms of service | Terms of use and MIT license reference; review before commercial launch. |
| 3. Refund policy | No payments or subscriptions; pricing/refunds notice explains this. |
| 4. Cookie policy | Project source does not set cookies, storage or tracking; external providers have own policies. |
| 5. Cookie consent banner | No project-operated optional tracking to consent to. Reassess if services or applicable requirements change; check live hosting. |
| 6. Form consents | No website forms; local file selection and explicit context warnings. Reassess before adding forms. |
| 7. Data minimization | Private default, selected columns only, no application telemetry; review metadata before sharing. |
| 8. Third-party SDKs | No mandatory third-party runtime dependency. Excel extra uses openpyxl and defusedxml (and transitive dependencies); Tkinter is Python's GUI interface. Dependency audit, CodeQL and Dependabot configured. Build tools and GitHub/PyPI are separate. Review resolved dependency versions and results before release. |
| 9. Dark patterns | No paid funnel or tracking consent controls in current site; no forced opt-in to full context. |
| 10. Hidden fees | No project payments. |
| 11. Fake reviews | No testimonials in project site source; do not fabricate endorsements or metrics. |
| 12. Unsupported claims | Demo labeled illustrative; unsigned Windows build not manually verified; no certification or guarantee. |
| 13. Alt text | Decorative logos have empty alt with adjacent text; informative README logo has descriptive alt. Review any future images. |
| 14. Color contrast | Palette checks in tests; manual rendered-page and desktop state checks still needed. |
| 15. Keyboard navigation | Skip link, focus indicators, desktop shortcuts; manual keyboard and assistive technology testing pending. |
| 16. Business details | Public maintainer account and contact route listed; legal identity/address not supplied. Confirm whether additional disclosures are required before commercial operation. |
| 17. Age consent | General-purpose local utility, no child accounts or age collection. Review separately if child-directed service or data collection is introduced. |
| 18. Unsubscribe link | No newsletter or marketing email system. Add a working opt-out before sending marketing emails. |
| 19. Stock image licensing | Repository website uses its own SVG and HTML/CSS demo, no external stock assets; review rights before adding assets. |
| 20. Data deletion | Clear active desktop results, user deletes exports separately. Platform-held data requests go to relevant provider; no secure erasure claim. |

Before launch: verify hosted pages and links, test keyboard and screen readers on real devices, review policies with maintainer and qualified adviser where appropriate, and verify CI results. Do not describe the checklist as proof of GDPR/WCAG compliance.

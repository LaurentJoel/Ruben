/**
 * Property-based tests for frontend components.
 * Properties 15, 16.
 */
import { describe, it, expect } from 'vitest'
import { render } from '@testing-library/react'
import fc from 'fast-check'
import { DiagnosticResult } from '../components/DiagnosticResult'
import { EstablishmentCard } from '../components/EstablishmentCard'
import type { DiagnosticAnswerResponse, EtablissementResult } from '../types'

const etablissementArb = fc.record<EtablissementResult>({
  id: fc.uuid(),
  nom: fc.string({ minLength: 1, maxLength: 50 }),
  distance_km: fc.float({ min: 0, max: 20, noNaN: true }),
  adresse: fc.string({ minLength: 1, maxLength: 100 }),
  telephone: fc.option(fc.string({ minLength: 8, maxLength: 15 }), { nil: null }),
  score: fc.float({ min: 0, max: 1, noNaN: true }),
})

const diagnosticResultArb = fc.record<DiagnosticAnswerResponse>({
  diagnostic: fc.string({ minLength: 1, maxLength: 50 }),
  specialite: fc.string({ minLength: 1, maxLength: 30 }),
  severite: fc.constantFrom('critique', 'eleve', 'modere', 'faible'),
  explication: fc.string({ minLength: 1, maxLength: 200 }),
  medicaments: fc.array(fc.string({ minLength: 1, maxLength: 20 })),
  etablissements: fc.array(etablissementArb, { minLength: 0, maxLength: 5 }),
})

// Feature: ruben-medical-orientation, Property 15: Alerte critique universelle
describe('DiagnosticResult', () => {
  it('renders critical alert first when severite is critique', () => {
    fc.assert(
      fc.property(
        diagnosticResultArb.map((r) => ({ ...r, severite: 'critique' as const })),
        (result) => {
          const { getByRole, container } = render(
            <DiagnosticResult result={result} onReset={() => {}} />
          )
          const alert = getByRole('alert')
          expect(alert).toHaveClass('alert-critical')
          // Alert must be the first child of the result container
          const resultDiv = container.querySelector('.diagnostic-result')
          expect(resultDiv?.firstElementChild).toBe(alert)
        }
      ),
      { numRuns: 100 }
    )
  })

  it('does not render critical alert when severite is not critique', () => {
    fc.assert(
      fc.property(
        diagnosticResultArb.map((r) => ({
          ...r,
          severite: fc.sample(fc.constantFrom('eleve', 'modere', 'faible' as const), 1)[0],
        })),
        (result) => {
          const { queryByRole } = render(
            <DiagnosticResult result={result} onReset={() => {}} />
          )
          const alert = queryByRole('alert')
          if (alert) {
            expect(alert).not.toHaveClass('alert-critical')
          }
        }
      ),
      { numRuns: 100 }
    )
  })
})

// Feature: ruben-medical-orientation, Property 16: Présence des boutons d'action
describe('EstablishmentCard', () => {
  it('always renders Itinéraire button', () => {
    fc.assert(
      fc.property(etablissementArb, (ets) => {
        const { getByText } = render(<EstablishmentCard etablissement={ets} />)
        const btn = getByText('Itinéraire')
        expect(btn).toBeTruthy()
        expect(btn.tagName).toBe('A')
      }),
      { numRuns: 100 }
    )
  })

  it('renders Appeler button when telephone is present', () => {
    fc.assert(
      fc.property(
        etablissementArb.filter((e) => e.telephone !== null),
        (ets) => {
          const { getByText } = render(<EstablishmentCard etablissement={ets} />)
          expect(getByText('Appeler')).toBeTruthy()
        }
      ),
      { numRuns: 100 }
    )
  })
})

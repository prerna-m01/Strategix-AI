import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { SectionCard } from './SectionCard'

describe('SectionCard', () => {
  it('shows a loading state', () => {
    render(
      <SectionCard
        title="Headcount"
        loading={true}
        error={null}
        data={null}
      >
        {() => <p>content</p>}
      </SectionCard>,
    )

    expect(screen.getByText('Loading…')).toBeInTheDocument()
  })

  it('shows an error state instead of stale/partial data', () => {
    render(
      <SectionCard
        title="Headcount"
        loading={false}
        error="Network error"
        data={null}
      >
        {() => <p>content</p>}
      </SectionCard>,
    )

    expect(screen.getByText(/Network error/)).toBeInTheDocument()
  })

  it('shows the empty-state message for an empty dataset', () => {
    render(
      <SectionCard
        title="Headcount"
        loading={false}
        error={null}
        data={[]}
        emptyMessage="No departments yet."
      >
        {() => <p>content</p>}
      </SectionCard>,
    )

    expect(screen.getByText('No departments yet.')).toBeInTheDocument()
  })

  it('renders children when data is present', () => {
    render(
      <SectionCard
        title="Headcount"
        loading={false}
        error={null}
        data={[{ id: 1 }]}
      >
        {(data) => <p>rows: {data.length}</p>}
      </SectionCard>,
    )

    expect(screen.getByText('rows: 1')).toBeInTheDocument()
  })

  it('offers a retry action on error', () => {
    const onRetry = vi.fn()

    render(
      <SectionCard
        title="Headcount"
        loading={false}
        error="Network error"
        data={null}
        onRetry={onRetry}
      >
        {() => <p>content</p>}
      </SectionCard>,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Retry' }))

    expect(onRetry).toHaveBeenCalledOnce()
  })
})

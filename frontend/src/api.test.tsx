import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { api, useApi } from './api'

afterEach(() => vi.unstubAllGlobals())

it('passes tenant scope and reports structured API errors', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: 'Input tenant mismatch' }), { status: 403 }))
  vi.stubGlobal('fetch', fetch)
  await expect(api('/events', 'tenant-2', {})).rejects.toThrow('Input tenant mismatch')
  expect(fetch).toHaveBeenCalledWith('/api/v1/events', expect.objectContaining({
    method: 'POST', headers: { 'X-Tenant-ID': 'tenant-2', 'Content-Type': 'application/json' },
  }))
})

it('renders a server-derived count after loading', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ total: 19 }))))
  function Count() {
    const query = useApi<{total: number}>('/dashboard/summary', 'tenant-1')
    return <output>{query.isPending ? 'Loading' : query.data?.total}</output>
  }
  const client = new QueryClient()
  const view = render(<QueryClientProvider client={client}><Count /></QueryClientProvider>)
  expect(screen.getByText('Loading')).toBeTruthy()
  expect(await screen.findByText('19')).toBeTruthy()
  view.unmount()
  client.clear()
})


import { ENTITIES, type EntityKey, type RecordRow } from '../lib/records'
import { apiFetch, apiPost, apiPut } from './client'

export const listRecords = (entity: EntityKey) => apiFetch<RecordRow[]>(ENTITIES[entity].path)

/** Adds a record, or replaces the one with this id. */
export const saveRecord = (
  entity: EntityKey,
  id: number | null,
  values: Record<string, string | number | null>,
) =>
  id === null
    ? apiPost<RecordRow>(ENTITIES[entity].path, values)
    : apiPut<RecordRow>(`${ENTITIES[entity].path}${id}`, values)

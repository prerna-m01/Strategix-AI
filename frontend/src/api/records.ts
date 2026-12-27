import { ENTITIES, type EntityKey, type RecordRow } from '../lib/records'
import { apiFetch } from './client'

export const listRecords = (entity: EntityKey) => apiFetch<RecordRow[]>(ENTITIES[entity].path)

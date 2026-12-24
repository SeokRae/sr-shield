import { readJson, send, text } from "../http.ts";
import type { Context } from "../types.ts";

export function listTasks({ store, res, user }: Context) {
  return send(res, 200, { tasks: store.tasks(user.id) });
}

export async function createTask({ store, req, res, user }: Context) {
  const data = await readJson(req);
  if (store.countTasks(user.id) >= user.taskLimit) {
    return send(res, 409, { error: "task limit reached" });
  }
  return send(res, 201, { id: store.addTask(user.id, text(data, "title", 200)) });
}

export function getTask({ store, res, user, params: [taskId] }: Context) {
  const task = store.task(user.id, taskId);
  return task ? send(res, 200, task) : send(res, 404, { error: "not found" });
}

export async function updateTask({ store, req, res, user, params: [taskId] }: Context) {
  const data = await readJson(req);
  const task = store.task(user.id, taskId);
  if (!task) return send(res, 404, { error: "not found" });
  const title = data.title === undefined ? task.title : text(data, "title", 200);
  const note = data.note === undefined ? task.note : text(data, "note", 4000);
  const done = data.done === undefined ? task.done : Number(data.done === true);
  store.saveTask(user.id, taskId, title, note, done);
  return send(res, 200, { id: taskId, title, note, done });
}

export function deleteTask({ store, res, user, params: [taskId] }: Context) {
  return store.removeTask(user.id, taskId)
    ? send(res, 200, { ok: true })
    : send(res, 404, { error: "not found" });
}

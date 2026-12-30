import { useQuery, useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { fetchTasks, fetchTasksByDate, createTask, updateTask, toggleTask, reorderTasks, deleteTask } from "../api/tasks";
import type { CreateTaskPayload, UpdateTaskPayload } from "../api/tasks";

const TASKS_KEY = ["tasks"];

// The calendar's day view lists tasks too, so it's refreshed whenever a task changes
function refreshTasks(queryClient: QueryClient) {
  queryClient.invalidateQueries({ queryKey: TASKS_KEY });
  queryClient.invalidateQueries({ queryKey: ["tasks-by-date"] });
  queryClient.invalidateQueries({ queryKey: ["calendar"] });
}

export function useTasks(assignedTo?: number) {
  return useQuery({
    queryKey: assignedTo !== undefined ? [...TASKS_KEY, assignedTo] : TASKS_KEY,
    queryFn: () => fetchTasks(assignedTo),
  });
}

export function useTasksByDate(date: string | null) {
  return useQuery({
    queryKey: ["tasks-by-date", date],
    queryFn: () => fetchTasksByDate(date!),
    enabled: date !== null,
  });
}

export function useCreateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateTaskPayload) => createTask(data),
    onSuccess: () => refreshTasks(queryClient),
  });
}

export function useUpdateTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: UpdateTaskPayload }) => updateTask(id, data),
    onSuccess: () => refreshTasks(queryClient),
  });
}

export function useToggleTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => toggleTask(id),
    onSuccess: () => refreshTasks(queryClient),
  });
}

export function useReorderTasks() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (ids: number[]) => reorderTasks(ids),
    onSuccess: () => refreshTasks(queryClient),
  });
}

export function useDeleteTask() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => deleteTask(id),
    onSuccess: () => refreshTasks(queryClient),
  });
}

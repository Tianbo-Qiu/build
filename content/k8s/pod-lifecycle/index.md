+++
title = 'Pod lifecycle and container health'
linkTitle = 'Pod lifecycle'
date = '2026-12-13T23:34:00Z'
+++

A {{< term pod >}} is an immutable shell around replaceable containers. Once the {{< term scheduler >}} binds a pod to a {{< term node >}}, the pod keeps that node, its IP address, its {{< term network-namespace "network namespace" >}}, and its {{< term volume "volumes" >}} until it is deleted; it never moves to another node. Inside that shell, the {{< term kubelet >}} starts, checks, restarts, and stops each container process on its own. Understanding how those two layers interact explains why a pod can stay `Running` while a container crashes in a loop, why a live process can still be broken, and why deleting a pod can drop traffic unless shutdown is coordinated with routing.

This note assumes familiarity with [The Kubernetes API](/k8s/api/) (`spec`, `status`, and conditions), [Services](/k8s/service/) (`EndpointSlices` and `kube-proxy`), [Sidecar containers](/k8s/sidecar/), and [Exit codes](/k8s/container/exit-codes/).

The pod lifecycle rests on five mechanisms:

- Three stages: initialization (`Pending`), steady-state running (`Running`), and termination.
- Three layers of status: pod phase, pod conditions, and per-container states.
- In-place container restarts governed by a {{< term restart-policy "restart policy" >}} and exponential backoff (`CrashLoopBackOff`).
- Three kinds of probes: {{< term startup-probe "startup" >}}, {{< term liveness-probe "liveness" >}}, and {{< term readiness-probe "readiness" >}}.
- Two {{< term lifecycle-hook "lifecycle hooks" >}}: `postStart` at startup and `preStop` during graceful shutdown.

![The three stages of a pod lifecycle. Stage 1, Initialization (phase Pending): bind pod to node and set up network, pull images and run init containers, start native sidecars. Stage 2, Run (phase Running): start app containers with postStart hook, run startup probe then liveness and readiness probes, and on exit or liveness failure restart the container in place with backoff. Stage 3, Termination (deleted or finished): remove pod from Services and run preStop hook, send SIGTERM to PID 1 within the grace period, then SIGKILL if still up, ending with the pod removed on deletion or marked Succeeded or Failed on natural exit.](lifecycle.svg)

## Three stages of a pod

Every pod moves forward through the same three stages and is never revived after it finishes:

1. Initialization (`Pending`): the {{< term api-server >}} stores the pod, the scheduler sets `spec.nodeName`, and the kubelet creates the pod sandbox (shared network and IPC namespaces), configures networking through the {{< term cni-plugin >}}, and mounts volumes. Any {{< term init-container "init containers" >}} then pull their images and run one by one to completion, and native {{< term sidecar-container "sidecar containers" >}} start in order and stay up, as detailed in [Sidecar containers](/k8s/sidecar/).
2. Run (`Running`): the kubelet asks the {{< term container-runtime >}} to pull the image for each regular container under `spec.containers`, creates and starts each container, and flips `status.phase` to `Running`. Each container runs its entrypoint alongside any `postStart` hook and is checked by its probes. If a container exits or fails a liveness probe, the kubelet restarts it inside the same pod without touching the pod shell.
3. Termination: a pod ends either by natural exit or by deletion. When all containers finish on their own and will not be restarted (such as a Job), the pod object stays in the cluster in `Succeeded` or `Failed` so its status and logs can still be inspected. When a pod is deleted, the API server sets `metadata.deletionTimestamp`, Services stop sending new connections, the kubelet runs `preStop` and sends `SIGTERM` (then `SIGKILL` after the grace period), and the API server removes the pod object once every container stops.

> [!WARNING] Regular containers do not wait for each other's image pulls
> Each container under `spec.containers` pulls its image and starts independently. If one container's image cannot be pulled, the other regular containers in the pod still start. Even when every pull succeeds, a slow image pull can delay one container long after the others are already running, so a regular container cannot assume another regular container is up yet. When startup order matters, declare the dependency as an init container or a native sidecar instead.

## Reading pod status in three layers

A single word cannot describe a pod that holds multiple containers, each with its own image pull, probes, and exit history. Kubernetes therefore reports pod status at three levels of detail inside `status`, and `kubectl get pods` compresses them into one summary column.

![Four rows showing a crashing pod's status next to annotations. Row 1: status.phase Running, the coarse stage of the pod. Row 2: status.conditions with PodScheduled True and Ready False, five True/False milestones. Row 3: status.containerStatuses with state waiting CrashLoopBackOff, lastState terminated exitCode 1, and restartCount 4, showing the current and previous run per container. Row 4: kubectl get pods STATUS shows CrashLoopBackOff, synthesized from waiting or terminated reasons or deletionTimestamp rather than phase.](status.svg)

Each layer answers a narrower question:

1. `status.phase`: coarse lifecycle stage of the whole pod (`Pending`, `Running`, `Succeeded`, `Failed`, or `Unknown`).
2. `status.conditions`: boolean milestones flipped to `True` in sequence—`PodScheduled`, `PodReadyToStartContainers` (sandbox and network ready), `Initialized`, `ContainersReady` (all readiness probes pass), and `Ready` (can receive Service traffic), introduced in [The Kubernetes API](/k8s/api/#status-conditions).
3. `status.containerStatuses`: one entry per container with `restartCount`, `ready`, `started`, current `state` (`waiting`, `running`, or `terminated`), and `lastState` from the previous run.

The `STATUS` column in `kubectl get pods` is not `status.phase`; it synthesizes the most urgent waiting or terminated reason across those layers plus metadata. For example, `ImagePullBackOff` (waiting: image pull failed, container never started) and `CrashLoopBackOff` (waiting: container started and crashed repeatedly, while `status.phase` stays `Running`) both surface there, as does `Terminating` whenever `metadata.deletionTimestamp` is set.

The five values of `status.phase`:

| Phase | Meaning |
| --- | --- |
| `Pending` | Accepted by the cluster, waiting for scheduling, image pulls, or init containers. |
| `Running` | Bound to a node, all containers created, and at least one container is running, starting, or restarting. |
| `Succeeded` | Every container exited with code 0 and will not be restarted. |
| `Failed` | Every container terminated, at least one exited with a non-zero code, and none will be restarted. |
| `Unknown` | The control plane cannot reach the kubelet on the pod's node to read its state. |

Inside `status.containerStatuses`, a container's `state` always takes one of three shapes:

- `waiting`: not yet running, with a `reason` such as `ContainerCreating`, `ImagePullBackOff`, or `CrashLoopBackOff`.
- `running`: currently executing, with `startedAt`.
- `terminated`: stopped, with `exitCode`, `signal`, `reason` (such as `Completed`, `Error`, or `OOMKilled`), and start/finish times.

To inspect the full three layers of a pod:

{{< parts >}}
kubectl get pod web | Read the pod named `web`.
-o jsonpath='{.status}' | Print only the `status` object. Using `-o yaml` prints the whole manifest, including `metadata` and `spec`.
{{< /parts >}}

`kubectl describe pod web` formats the same `phase`, `conditions`, and `containerStatuses` (`State` and `Last State`) alongside recent cluster Events.

## Container restarts and CrashLoopBackOff

When a container's main process exits, Kubernetes does not replace the pod. The kubelet starts a fresh container instance inside the same pod, on the same node, attached to the same IP address and volumes. Everything written inside the container's own writable filesystem layer is discarded, and the new process gets a fresh PID namespace; data stored in a mounted volume survives. Replacing the pod itself only happens one layer up: if the pod is deleted, evicted, or its node fails, a controller such as a {{< term replicaset >}} or {{< term deployment >}} creates a new pod with a new name and IP address.

![Flow when a container exits or fails a startup or liveness probe. The kubelet checks the pod restartPolicy (Always, OnFailure, Never). With Never, or exit 0 with OnFailure, no restart happens and the pod moves to Succeeded or Failed. On a first crash, the kubelet starts a new container instance and increments restartCount. On repeated crashes, the container enters CrashLoopBackOff (10s, 20s, 40s, 80s, 160s, capped at 5 minutes, resetting after 10 minutes of running) before each restart. The new container replaces the process and writable filesystem inside the same pod shell, while the node, pod IP, network, and volumes survive.](restart.svg)

The kubelet follows four steps when a container stops:

1. A container exits (zero or non-zero) or fails its `startupProbe` or `livenessProbe`.
2. The kubelet checks `spec.restartPolicy` (`Always`, `OnFailure`, or `Never`). If the policy forbids a restart, the pod ends in `Succeeded` or `Failed`.
3. On a first crash, the kubelet restarts the container immediately. On repeated crashes, it waits an exponential backoff delay so a broken container does not spin the node's CPU or flood logs: 10 s, 20 s, 40 s, 80 s, 160 s, capped at 5 minutes (300 seconds). While waiting, `state.waiting.reason` is {{< term crashloopbackoff "CrashLoopBackOff" >}}. Once the container runs without crashing for 10 minutes, the backoff timer resets to zero.
4. When the timer expires, the kubelet starts a fresh container instance inside the same pod shell (same node, IP, and volumes; fresh process and writable filesystem) and increments `restartCount`.

The pod's `spec.restartPolicy` applies to all regular containers in the pod:

| `restartPolicy` | Exit code 0 | Non-zero exit code | Typical workload |
| --- | --- | --- | --- |
| `Always` (default) | Restart | Restart | Long-running services (Deployments, DaemonSets, StatefulSets) |
| `OnFailure` | Do not restart | Restart | Batch tasks that retry on error (Jobs) |
| `Never` | Do not restart | Do not restart | One-off runs or debugging pods where failure stops execution |

Because each crash creates a new container instance, `kubectl logs` shows only the current instance, which may be empty while the container sits in `CrashLoopBackOff`. Passing `--previous` reads the logs of the terminated instance recorded in `lastState`:

{{< parts >}}
kubectl logs | Print standard output and standard error from a container.
web | The pod name.
--previous | Read logs from the container instance that ran just before the last restart.
+ -c app | Which container in a multi-container pod; omitted when the pod has only one container.
{{< /parts >}}

The exit code in `lastState.terminated.exitCode` shows why that instance stopped. For example, `137` points to `SIGKILL` or an out-of-memory kill (`OOMKilled`), covered in [Exit codes](/k8s/container/exit-codes/).

## Probes: startup, liveness, and readiness

Watching a container's PID catches crashes, not hangs. A web server stuck in a deadlock, an infinite loop, or an exhausted thread pool still has a running PID 1, so the kubelet treats it as healthy unless configured to check inside it. A probe is a periodic check the kubelet runs against a container to verify its health.

Kubernetes has three kinds of probes, each answering a different question and triggering a different action on failure:

| Probe | Question it answers | What to check | Action after `failureThreshold` failures |
| --- | --- | --- | --- |
| `startupProbe` | Has the application finished booting? | One-time boot readiness; pauses liveness and readiness until it passes once. | Kill and restart the container (per `restartPolicy`). |
| `livenessProbe` | Is the process still healthy? | This process itself only—never external databases or downstream services. | Kill and restart the container (per `restartPolicy`). |
| `readinessProbe` | Can it handle traffic right now? | Ability to serve requests, including needed dependencies. | Mark container not ready in Service {{< term endpointslice "EndpointSlices" >}} (stops new Service traffic); no restart. |

![Probe flow after a container starts. If configured, startupProbe runs first (skipped if unset): failing failureThreshold times kills and restarts the container, while a single success enables the steady-state probes. In steady state, livenessProbe and readinessProbe run in parallel: livenessProbe failure kills and restarts the container, whereas readinessProbe failure sets Ready to False and marks the pod unready in EndpointSlices without restarting, continuing to probe until successThreshold passes mark it ready again.](probes.svg)

The kubelet steps through the configured probes in order:

1. The container starts. Without a `readinessProbe`, Kubernetes considers it ready immediately, so a {{< term service >}} can send traffic before the server inside begins listening. With a `readinessProbe`, it starts unready (`Ready` is `False`).
2. If a `startupProbe` is configured, it runs first while `livenessProbe` and `readinessProbe` stay paused (and the container stays unready). Failing `failureThreshold` times kills and restarts the container.
3. A single `startupProbe` success—or skipping step 2 when no `startupProbe` is set—enables the steady-state probes.
4. `readinessProbe` and `livenessProbe` then run in parallel. Failing `readinessProbe` marks the pod not ready in Service `EndpointSlices` (stopping new Service traffic without restarting the container), and marks it ready again once `successThreshold` checks pass. Failing `livenessProbe` kills and restarts the container according to `restartPolicy`.

A slow-starting application, such as a service that loads a large model or warms a cache for two minutes, shows why `startupProbe` exists. Without it, a `livenessProbe` with a 10-second period and a failure threshold of 3 kills the container after 30 seconds, trapping it in an endless restart loop before boot finishes. Stretching `livenessProbe`'s `initialDelaySeconds` or `periodSeconds` instead delays detecting real deadlocks later. Separating `startupProbe` gives boot up to `failureThreshold × periodSeconds` (for example, `30 × 10 s = 300 s`), then hands over immediately to a fast `livenessProbe` and `readinessProbe`.

Every probe uses one of four check mechanisms, all executed by the kubelet:

- `httpGet`: sends an HTTP GET request to the container's IP and port; any status code from `200` through `399` counts as success.
- `tcpSocket`: opens a TCP connection to the specified port; a completed handshake counts as success.
- `exec`: runs a command inside the container's namespaces and cgroups; exit code `0` counts as success.
- `grpc`: calls the standard gRPC Health Checking Protocol on a numeric port (plaintext by default); a `SERVING` response counts as success.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: api
spec:
  containers:
  - name: api
    image: example/api:1.0
    ports:
    - containerPort: 8080
    startupProbe:
      httpGet:
        path: /healthz
        port: 8080
      periodSeconds: 10
      failureThreshold: 30        # up to 5 minutes to boot
    livenessProbe:
      httpGet:
        path: /healthz
        port: 8080
      periodSeconds: 10
      timeoutSeconds: 1
      failureThreshold: 3
    readinessProbe:
      httpGet:
        path: /readyz
        port: 8080
      periodSeconds: 5
      successThreshold: 1
```

Five timing fields shape every probe:

- `initialDelaySeconds` (default `0`): seconds to wait after the container starts before running the first check.
- `periodSeconds` (default `10`): how often to run the probe.
- `timeoutSeconds` (default `1`): how long to wait for a response before counting the attempt as failed.
- `failureThreshold` (default `3`): consecutive failures required before acting.
- `successThreshold` (default `1`): consecutive successes required to flip from failed back to healthy; must remain `1` for startup and liveness probes.

`livenessProbe` and `startupProbe` also accept a probe-level `terminationGracePeriodSeconds` override. When a pod has a long shutdown grace period for draining traffic, a probe-level override lets the kubelet kill a wedged container quickly without waiting out the full pod grace period.

> [!WARNING] Never check external dependencies in a liveness probe
> A liveness endpoint (`/healthz`) checks only whether this process itself is alive and responsive. Checking an external database in a liveness probe causes Kubernetes to restart every pod in a fleet when the database blips, turning a brief dependency hiccup into simultaneous cold starts that overload the database further when it recovers. A readiness endpoint (`/readyz`) can safely check dependencies, because failing it removes the pod from Service routing until it recovers without killing the process.

## Lifecycle hooks: postStart and preStop

Probes observe a container from the outside; lifecycle hooks run a short action at two transitions of the container's own life, startup and shutdown. Both hooks support three handlers: `exec` (a command inside the container), `httpGet` (an HTTP request from the kubelet), and `sleep` (a kubelet-managed pause that needs no `sleep` binary inside minimal images, stable since Kubernetes 1.34).

![Three horizontal timelines comparing initContainer, postStart, and preStop. initContainer: 1. initContainer runs to completion, 2. app entrypoint starts. postStart: 1. entrypoint and postStart start together with no order guarantee, 2. container stays in ContainerCreating, 3. postStart finishes and container becomes Running (or is killed on failure). preStop: 1. termination starts on delete, eviction, or probe failure, 2. preStop runs synchronously, 3. preStop finishes and kubelet sends SIGTERM.](hooks.svg)

| Hook | When it runs | Ordering | Effect while running | If it fails |
| --- | --- | --- | --- | --- |
| `postStart` | Right after container creation | Concurrent with the entrypoint | Container stays in `ContainerCreating` (not `Running`) | Kubelet kills the container and applies `restartPolicy` |
| `preStop` | Right before container termination | Synchronous, before `SIGTERM` | Delays `SIGTERM` within the shutdown grace period | Kubelet logs a `FailedPreStopHook` event and sends `SIGTERM` anyway |

> [!WARNING] A postStart hook blocks the next container in the pod
> The kubelet creates and starts regular containers in `spec.containers` one by one in spec order. Although a container's `postStart` hook runs asynchronously alongside its own entrypoint, the kubelet waits for that `postStart` hook to finish before creating and starting the next container in the pod (a kubelet implementation detail that is not a guaranteed API contract). A hanging `postStart` hook therefore stalls both its own container (`ContainerCreating`) and any containers listed after it.

Because `postStart` runs concurrently with the container's entrypoint, Kubernetes does not guarantee that `postStart` finishes before the entrypoint starts, nor that the entrypoint has bound its port before `postStart` runs. That race makes `httpGet` fragile in `postStart`. The hook must also succeed for the container to keep running: even if the main process is healthy, a failed `postStart` hook causes the kubelet to kill the container and apply `restartPolicy`. When setup must finish strictly before the application starts, an init container is the right mechanism: it runs to completion in its own image before any app container is created.

`preStop` runs synchronously before `SIGTERM` whenever a container is stopped—whether by pod deletion, eviction, or a failed liveness probe. Because it blocks `SIGTERM`, it lets a container run a clean shutdown command or wait briefly before closing its listening socket.

## Graceful shutdown and the routing race

Deleting a pod sets off two independent paths that run in parallel across the cluster. Understanding that race explains why pods sometimes return connection errors during rolling updates even when the application handles `SIGTERM` cleanly.

![Sequence diagram of graceful pod shutdown across five actors: kubectl, API server, EndpointSlice and kube-proxy, kubelet, and container. kubectl sends DELETE pod to the API server, which sets deletionTimestamp (shown as Terminating). Two paths then run in parallel. On the traffic path, the API server notifies EndpointSlice and kube-proxy via watch, which mark the endpoint terminating and update node routing rules. On the container path, sharing terminationGracePeriodSeconds (default 30 seconds), the API server notifies the kubelet, which runs the preStop hook, waits for it to finish, sends SIGTERM to PID 1, lets the container drain requests and exit, sends SIGKILL if the grace period expires, and reports the container terminated. Finally, the API server deletes the pod from etcd.](shutdown.svg)

Deleting a pod runs through four steps:

1. `kubectl delete pod` sends a `DELETE` request to the API server.
2. The API server does not erase the pod from {{< term etcd >}} yet. It sets `metadata.deletionTimestamp` (which `kubectl get pods` displays as `Terminating`) and starts the shutdown clock (`spec.terminationGracePeriodSeconds`, 30 seconds by default).
3. Two independent paths then react in parallel over API watches:
   - Traffic path (3a): the EndpointSlice controller marks the pod's endpoint as terminating (not ready for new connections), and {{< term kube-proxy >}} on every node rewrites its packet-forwarding rules (such as iptables or IPVS) to stop sending new traffic to that pod IP. External load balancers update their target lists on their own schedule.
   - Container path (3b): the kubelet on the pod's node starts `preStop`. Only after `preStop` completes does the kubelet send `SIGTERM` to PID 1 in each container. If any process is still alive when `terminationGracePeriodSeconds` runs out, the kubelet sends `SIGKILL`.
4. Once all containers have exited and the kubelet reports them terminated, the API server deletes the pod object from etcd.

Because both paths run concurrently, the kubelet can deliver `SIGTERM` to a fast-reacting application milliseconds before every node's kube-proxy finishes removing the pod's IP. If the server closes its listening socket immediately on `SIGTERM`, packets still in flight from nodes with stale rules hit a closed port and fail with connection refused.

A short `preStop` pause absorbs that propagation delay while the server keeps accepting and finishing requests:

```yaml
spec:
  terminationGracePeriodSeconds: 45
  containers:
  - name: api
    image: example/api:1.0
    lifecycle:
      preStop:
        sleep:
          seconds: 10
```

> [!NOTE] preStop and SIGTERM share one grace period
> The `preStop` hook and the post-`SIGTERM` drain share one budget: `terminationGracePeriodSeconds` (30 seconds by default). In the manifest above, the 10-second `preStop` sleep leaves 35 seconds after `SIGTERM` for in-flight requests to finish before `SIGKILL` arrives. If a `preStop` hook outlasts the entire grace period, the kubelet requests a single 2-second grace extension so `SIGTERM` still reaches the process before `SIGKILL`.

For pods with native sidecars, the kubelet finishes stopping every regular app container before it runs `preStop` and `SIGTERM` on the sidecars, as shown in [Sidecar containers](/k8s/sidecar/#start-and-stop-order).

References: [Pod Lifecycle (Kubernetes docs)](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/), [Configure Liveness, Readiness and Startup Probes (Kubernetes docs)](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/), [Container Lifecycle Hooks (Kubernetes docs)](https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/), [Pod Termination (Kubernetes docs)](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)

goit-argo GitOps Repository

Project Description

This repository stores Kubernetes manifests used by Argo CD for GitOps deployment.

Argo CD is installed in an Amazon EKS cluster from the infrastructure repository:

https://github.com/liudmyla86/eks-vpc-cluster

The ApplicationSet in this repository watches the directory pattern:

namespace/*

Each directory under namespace/ is automatically converted into an Argo CD Application.

Repository Structure

goit-argo/
├── applicationset.yaml
├── namespace/
│   ├── application/
│   │   ├── demo-nginx.yaml
│   │   └── ns.yaml
│   └── infra-tools/
│       └── ns.yaml
└── README.md

Namespaces

application

Defined in:

namespace/application/ns.yaml

This namespace contains the demo Nginx application.

infra-tools

Defined in:

namespace/infra-tools/ns.yaml

This namespace is used for infrastructure tools such as Argo CD.

Demo Application

The demo application manifest is:

namespace/application/demo-nginx.yaml

It creates:

Deployment: demo-nginx
Namespace: application
Replicas: 2
Image: nginx:1.27-alpine
Container port: 80

ApplicationSet

The file:

applicationset.yaml

creates an Argo CD ApplicationSet.

It uses the Git directory generator and scans:

namespace/*

The discovered directories are:

namespace/application
namespace/infra-tools

For each directory, Argo CD creates an Application automatically.

The sync policy is configured with:

syncPolicy:
  automated:
    prune: true
    selfHeal: true

This enables:

automatic synchronization

automatic cleanup of removed resources

self-healing when cluster resources drift from Git

Bootstrap ApplicationSet

After Argo CD is installed in the EKS cluster, apply the ApplicationSet once:

kubectl apply -f applicationset.yaml

Expected result:

applicationset.argoproj.io/namespaces created

Verify:

kubectl get applicationsets -n infra-tools

GitOps Workflow

The workflow is:

Developer
   |
   | git push
   v
GitHub Repository
   |
   | ApplicationSet watches namespace/*
   v
Argo CD
   |
   | automatic sync
   v
Amazon EKS
   |
   v
Kubernetes Deployment and Pods

Git is the source of truth for the Kubernetes resources.

Push Changes

After changing Kubernetes manifests:

git add .
git commit -m "Update GitOps manifests"
git push

Argo CD automatically detects the Git change and synchronizes the cluster.

No manual kubectl apply is required for the demo application.

Verify Argo CD Applications

Run:

kubectl get applications -n infra-tools

Expected result:

NAME          SYNC STATUS   HEALTH STATUS
application   Synced        Healthy
infra-tools   Synced        Healthy

This confirms that the ApplicationSet successfully discovered both directories under namespace/*.

Verify Deployment

Check the Deployment:

kubectl get deploy -n application

Expected result:

NAME         READY   UP-TO-DATE   AVAILABLE
demo-nginx   2/2     2            2

Check the pods:

kubectl get pods -n application

Expected result: two demo-nginx pods with status:

Running

Access Demo Application

Run:

kubectl -n application port-forward deployment/demo-nginx 8081:80

Open:

http://localhost:8081

Expected page:

Welcome to nginx!

Open Argo CD UI

Run:

kubectl -n infra-tools port-forward svc/argocd-server 8080:80

Open:

http://localhost:8080

The Argo CD UI should show:

application   Synced / Healthy
infra-tools   Synced / Healthy

Troubleshooting

During the first deployment, both Nginx pods remained in Pending.

The Kubernetes events were checked with:

kubectl get events -n application --sort-by=.lastTimestamp

The scheduler reported:

0/2 nodes are available:
1 Too many pods,
1 node(s) had untolerated taint(s)

The EKS CPU node group was scaled to provide additional scheduling capacity.

After the additional CPU node became Ready, Kubernetes automatically scheduled both Nginx pods and Argo CD reported:

Synced / Healthy

Result

This repository demonstrates:

GitOps repository structure

Kubernetes namespace manifests

Argo CD ApplicationSet

Git directory generator

automatic synchronization after git push

automatic pruning

self-healing

Kubernetes Deployment creation

pod health verification

Argo CD health and sync status

demo application access using kubectl port-forward
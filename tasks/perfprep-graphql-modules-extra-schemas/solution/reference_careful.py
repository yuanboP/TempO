diff --git a/packages/core/src/graphql-module.ts b/packages/core/src/graphql-module.ts
index bd877dc5..53cc4458 100644
--- a/packages/core/src/graphql-module.ts
+++ b/packages/core/src/graphql-module.ts
@@ -1,4 +1,4 @@
-import { IResolvers, makeExecutableSchema, SchemaDirectiveVisitor } from 'graphql-tools';
+import { IResolvers, makeExecutableSchema, SchemaDirectiveVisitor, mergeSchemas } from 'graphql-tools';
 import { mergeGraphQLSchemas, mergeResolvers } from '@graphql-modules/epoxy';
 import { Provider, ModuleContext, Injector } from './di';
 import { DocumentNode, print, GraphQLSchema } from 'graphql';
@@ -73,6 +73,7 @@ export interface GraphQLModuleOptions<Config, Request, Context> {
   /** Object map between `Type.field` to a function(s) that will wrap the resolver of the field  */
   resolversComposition?: GraphQLModuleOption<IResolversComposerMapping, Config, Request, Context>;
   schemaDirectives?: GraphQLModuleOption<ISchemaDirectives, Config, Request, Context>;
+  extraSchemas?: GraphQLModuleOption<GraphQLSchema[], Config, Request, Context>;
 }
 
 /**
@@ -94,6 +95,7 @@ export interface ModuleCache<Request, Context> {
   schemaDirectives: ISchemaDirectives;
   contextBuilder: (req: Request) => Promise<Context>;
   modulesMap: ModulesMap<Request>;
+  extraSchemas: GraphQLSchema[];
 }
 
 /**
@@ -113,6 +115,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     schemaDirectives: undefined,
     contextBuilder: undefined,
     modulesMap: undefined,
+    extraSchemas: undefined,
   };
 
   /**
@@ -214,6 +217,19 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     return this._cache.schemaDirectives;
   }
 
+  get selfExtraSchemas(): GraphQLSchema[] {
+    let extraSchemas = new Array<GraphQLSchema>();
+    const extraSchemasDefinitions = this._options.extraSchemas;
+    if (extraSchemasDefinitions) {
+      if (typeof extraSchemasDefinitions === 'function') {
+        extraSchemas = extraSchemasDefinitions(this);
+      } else {
+        extraSchemas = extraSchemasDefinitions;
+      }
+    }
+    return extraSchemas;
+  }
+
   /**
    * Returns the GraphQL type definitions of the module
    * @return a `string` with the merged type definitions
@@ -273,7 +289,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     providers.unshift(
       {
         provide: ModuleConfig(this),
-        useValue: this._moduleConfig,
+        useValue: this.config,
       },
     );
     return providers;
@@ -312,6 +328,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     const importsInjectors = new Set<Injector>();
     const importsContextBuilders = new Set<(req: Request) => Promise<Context>>();
     const importsSchemaDirectives = new Set<ISchemaDirectives>();
+    const importsExtraSchemas = new Set<GraphQLSchema>();
     for (let module of imports) {
       const moduleName = typeof module === 'string' ? module : module.name;
       module = modulesMap.get(moduleName);
@@ -326,6 +343,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
       const typeDefs = module._cache.typeDefs;
       const contextBuilder = module._cache.contextBuilder;
       const schemaDirectives = module._cache.schemaDirectives;
+      const extraSchemas = module._cache.extraSchemas;
 
       importsInjectors.add(injector);
       importsResolvers.add(resolvers);
@@ -340,6 +358,9 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
       }
       importsContextBuilders.add(contextBuilder);
       importsSchemaDirectives.add(schemaDirectives);
+      for (const extraSchema of extraSchemas) {
+        importsExtraSchemas.add(extraSchema);
+      }
     }
 
     const injector = new Injector(this.name);
@@ -390,13 +411,23 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
 
     this._cache.schemaDirectives = mergedSchemaDirectives;
 
+    const extraSchemas = this.selfExtraSchemas;
+    const allExtraSchemas = new Set(importsExtraSchemas);
+
+    for (const extraSchema of extraSchemas) {
+      allExtraSchemas.add(extraSchema);
+    }
+
+    this._cache.extraSchemas = [...allExtraSchemas];
+
     try {
-      if (typeDefsToBeMerged.size) {
+      if (typeDefsToBeMerged.size || allExtraSchemas.size) {
         const mergedTypeDefs = mergeGraphQLSchemas([...typeDefsToBeMerged]);
         this._cache.typeDefs = mergedTypeDefs;
-        this._cache.schema = makeExecutableSchema({
+        const localSchema = makeExecutableSchema({
           typeDefs: mergedTypeDefs,
           resolvers: composedResolvers,
+          schemaDirectives: mergedSchemaDirectives,
           resolverValidationOptions: {
             requireResolversForArgs: false,
             requireResolversForNonScalar: false,
@@ -404,7 +435,9 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
             requireResolversForResolveType: false,
             allowResolversNotInSchema: true,
           },
-          schemaDirectives: this.schemaDirectives,
+        });
+        this._cache.schema = mergeSchemas({
+          schemas: [localSchema, ...allExtraSchemas],
         });
       }
     } catch (e) {
@@ -423,7 +456,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     this._cache.contextBuilder = async networkRequest => {
       const importsContextArr$ = [...importsContextBuilders].map(contextBuilder => contextBuilder(networkRequest));
       const importsContextArr = await Promise.all(importsContextArr$);
-      const importsContext = importsContextArr.reduce((acc, curr) => ({ ...acc, ...curr as any }), {});
+      const importsContext = deepmerge.all(importsContextArr as any[]) as any;
       const moduleContext = await (this._options.contextBuilder ? this._options.contextBuilder(networkRequest, importsContext, this._cache.injector) : async () => ({}));
       const builtResult = {
         ...importsContext,
@@ -462,7 +495,12 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
    *
    * @param request - the network request from `connect`, `express`, etc...
    */
-  context = async (request: Request) => this.contextBuilder(request) as Promise<ModuleContext<Context>>;
+  context = async (request: Request): Promise<ModuleContext<Context>> => {
+    const moduleContext = await this.contextBuilder(request);
+    return {
+      ...moduleContext as any,
+    };
+  }
 
   get modulesMap() {
     if (!this._cache.modulesMap) {
@@ -583,6 +621,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     const providersSet = new Set<Provider<any>>();
     const resolversCompositionSet = new Set<IResolversComposerMapping>();
     const schemaDirectivesSet = new Set<ISchemaDirectives>();
+    const extraSchemasSet = new Set<GraphQLSchema>();
     for (const module of modules) {
       const subMergedModuleNames = module.name.split('+');
       for (const subMergedModuleName of subMergedModuleNames) {
@@ -608,6 +647,9 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
       }
       resolversCompositionSet.add(module.selfResolversComposition);
       schemaDirectivesSet.add(module.selfSchemaDirectives);
+      for (const extraSchema of module.selfExtraSchemas) {
+        extraSchemasSet.add(extraSchema);
+      }
     }
 
     const name = [...nameSet].join('+');
@@ -626,6 +668,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
     const providers = [...providersSet];
     const resolversComposition = deepmerge.all([...resolversCompositionSet]);
     const schemaDirectives = deepmerge.all([...schemaDirectivesSet]) as ISchemaDirectives;
+    const extraSchemas = [...extraSchemasSet];
     return new GraphQLModule<Config, Request, Context>({
       name,
       typeDefs,
@@ -635,6 +678,7 @@ export class GraphQLModule<Config = any, Request = any, Context = any> {
       providers,
       resolversComposition,
       schemaDirectives,
+      extraSchemas,
     });
   }
 }

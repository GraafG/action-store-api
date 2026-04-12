"""GraphQL query and mutation strings for the Action API."""

# ─── Auth ────────────────────────────────────────────────────────────────────

LOGIN = (
    "mutation Login($input: LoginInput!) {"
    "  login(input: $input) {"
    "    result { accessToken refreshToken }"
    "    error { type }"
    "  }"
    "}"
)

REFRESH_TOKEN = (
    "mutation RefreshToken($input: RefreshTokenInput!) {"
    "  refreshToken(input: $input) {"
    "    accessToken refreshToken"
    "  }"
    "}"
)

FORGOT_PASSWORD = (
    "mutation ForgotPassword($email: String!) {"
    "  forgotPassword(email: $email)"
    "}"
)

REGISTER_FULL_ACCOUNT = (
    "mutation RegisterFullAccount("
    "  $email: String!, $firstName: String, $lastName: String,"
    "  $birthDate: String, $password: String!,"
    "  $parentalConsent: Boolean! = true,"
    "  $termsConditions: Boolean! = true,"
    "  $personalisationConsent: Boolean! = true,"
    "  $includeNewsletterSubscription: Boolean!,"
    '  $source: String = "MOBILE_APP",'
    '  $entrySource: String = "registratieformulier"'
    ") {"
    "  registerFullAccount("
    "    email: $email, firstName: $firstName, lastName: $lastName,"
    "    birthDate: $birthDate, password: $password,"
    "    parentalConsent: $parentalConsent,"
    "    termsConditions: $termsConditions,"
    "    personalisationConsent: $personalisationConsent,"
    "    includeNewsletterSubscription: $includeNewsletterSubscription,"
    "    source: $source, entrySource: $entrySource"
    "  ) {"
    "    result { accessToken refreshToken }"
    "    error { type }"
    "  }"
    "}"
)

RESEND_VERIFICATION = (
    "mutation ResendVerificationCode($input: ResendVerificationInput!) {"
    "  resendVerification(input: $input) { error }"
    "}"
)

CHANGE_PASSWORD = (
    "mutation ChangePassword($currentPassword: String!, $newPassword: String!) {"
    "  changePasswordV2(currentPassword: $currentPassword, newPassword: $newPassword) {"
    "    success error { message type }"
    "  }"
    "}"
)

VERIFY_EMAIL_CODE = (
    "mutation VerifyEmailCode("
    "  $codeFromEmail: String!, $vToken: String!,"
    "  $currentEmail: String!, $newEmail: String!"
    ") {"
    "  verifyEmailCode("
    "    codeFromEmail: $codeFromEmail, vToken: $vToken,"
    "    currentEmail: $currentEmail, newEmail: $newEmail"
    "  ) {"
    "    success error { message type }"
    "  }"
    "}"
)

DELETE_ACCOUNT = (
    "mutation DeleteAccount { deleteAccount { success } }"
)

# ─── Account ─────────────────────────────────────────────────────────────────

GET_CURRENT_USER = (
    "query GetCurrentUser {"
    "  currentUser {"
    "    id firstName lastName dateOfBirth email"
    "    loyaltyCard { matrixCode }"
    "    personalisationConsent crmId"
    "  }"
    "}"
)

UPDATE_USER_DATA = (
    "mutation UpdateUserData($firstName: String!, $lastName: String!, $dob: String!) {"
    "  updateUserData(firstName: $firstName, lastName: $lastName, dob: $dob) {"
    "    success"
    "  }"
    "}"
)

GET_FULL_ACCOUNT_PREFERENCES = (
    "query FullAccountPreferences {"
    "  fullAccountPreferences {"
    "    promoNewsletterOptIn inspirationNewsLetterOptIn reviewOptIn"
    "  }"
    "}"
)

UPDATE_FULL_ACCOUNT_PREFERENCES = (
    "mutation UpdateFullAccountPreferencesV2("
    "  $source: Source! = MOBILE_APP,"
    '  $entrySource: String! = "Preference_center",'
    "  $personalizationOptIn: Boolean,"
    "  $promoNewsletterOptIn: Boolean,"
    "  $inspirationNewsLetterOptIn: Boolean,"
    "  $reviewOptIn: Boolean"
    ") {"
    "  updateFullAccountPreferencesV2("
    "    source: $source, entrySource: $entrySource,"
    "    personalizationOptIn: $personalizationOptIn,"
    "    promoNewsletterOptIn: $promoNewsletterOptIn,"
    "    inspirationNewsLetterOptIn: $inspirationNewsLetterOptIn,"
    "    reviewOptIn: $reviewOptIn"
    "  ) {"
    "    success error { message type }"
    "  }"
    "}"
)

GET_CUSTOMER_INTERESTS = (
    "query GetCustomerInterests {"
    "  customerInterests {"
    "    interests { key enabled label }"
    "    living { key enabled label options { key enabled label } }"
    "  }"
    "}"
)

SAVE_CUSTOMER_INTERESTS = (
    "mutation SaveCustomerInterests($items: [CustomerInterestItemInput!]!) {"
    "  saveCustomerInterests(items: $items) { success }"
    "}"
)

# ─── Receipts ────────────────────────────────────────────────────────────────

GET_RECEIPTS = (
    "query GetReceipts($offset: String) {"
    "  receiptList(offset: $offset) {"
    "    receipts {"
    "      id dateTime"
    "      store { name id }"
    "      price { currency total }"
    "    }"
    "    offset"
    "  }"
    "}"
)

GET_SINGLE_RECEIPT = (
    "query GetSingleReceipt($receiptId: String!) {"
    "  receipt(id: $receiptId) {"
    "    receiptNumber dateTime"
    "    store { address }"
    "    price {"
    "      currency total subTotal employeeDiscount otherDiscounts"
    "      vat {"
    "        total { vatAmount totalIncludingVat totalExcludingVat }"
    "        perPercentage {"
    "          percentage"
    "          specification { vatAmount totalIncludingVat totalExcludingVat }"
    "        }"
    "      }"
    "    }"
    "    totalQuantity barcode qrCode"
    "    products {"
    "      code description totalPrice"
    "      price { adjustedSalesPrice regularSalesPrice }"
    "      quantity"
    "    }"
    "    paymentMethods membershipId warrantyYears"
    "  }"
    "}"
)

# ─── Products ────────────────────────────────────────────────────────────────

_PRODUCT_FIELDS = (
    " fragment productFields on Product {"
    "  code category description href"
    "  labels { energyLabel }"
    "  listerStickers { code value }"
    "  image isDeal isNew"
    "  price {"
    "    currencyPosition currencyCode"
    "    current { whole fractional amount formatted }"
    "  }"
    "}"
)

PRODUCT_SEARCH = (
    "query ProductSearch($input: SearchProductsInput!) {"
    "  searchProducts(input: $input) {"
    "    productResults {"
    "      searchProducts { product { __typename ...productFields } }"
    "      pagination { numberOfPages numberOfResults }"
    "    }"
    "  }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

PRODUCT_SEARCH_WITH_SUGGESTIONS = (
    "query ProductSearchWithSuggestions($input: SearchWithSuggestionsInput!) {"
    "  searchWithSuggestions(input: $input) {"
    "    productResults {"
    "      searchProducts { product { __typename ...productFields } }"
    "    }"
    "  }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

GET_PRODUCT_BY_CODE = (
    "query GetProductDetailsByCode($code: String!) {"
    "  product(code: $code) {"
    "    __typename ... on Product {"
    "      code category description href image isDeal isNew"
    "      aisleName assets"
    "      brandInfo { name url brandId type content { logoImageUrl } }"
    "      price {"
    "        currencyPosition currencyCode"
    "        current { whole fractional amount formatted }"
    "      }"
    "    }"
    "  }"
    "}"
)

GET_PRODUCT_BY_EAN = (
    "query GetProductCodeFromEan($ean: String!) {"
    "  productByEan(ean: $ean) { __typename ... on Product { code } }"
    "}"
)

GET_PRODUCTS_BY_CODES = (
    "query GetProductsByCodes($codes: [String!]!) {"
    "  products(codes: $codes) { __typename ...productFields }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

RELATED_PRODUCTS_SEARCH = (
    "query RelatedProductsSearch($input: SearchRelatedProductsInput!) {"
    "  searchRelatedProducts(input: $input) {"
    "    productResults {"
    "      searchProducts { product { __typename ...productFields } }"
    "    }"
    "  }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

# ─── Favorites ───────────────────────────────────────────────────────────────

GET_FAVORITE_LISTS = (
    "query GetFavoriteLists {"
    "  favoritesGetListsV2 {"
    "    maxProductsPerList"
    "    lists { id name isDefault lastModifiedDateTime createdAtDateTime }"
    "  }"
    "}"
)

GET_ITEMS_ON_FAVORITE_LIST = (
    "query GetItemsOnFavoriteList($listId: String!) {"
    "  favoritesGetList(id: $listId) {"
    "    items {"
    "      amount isStruckThrough"
    "      product { __typename ...productFields }"
    "    }"
    "  }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

CHANGE_FAVORITE_LIST = (
    "mutation ChangeFavoriteList($listId: String!, $name: String!, $createdAt: String!) {"
    "  favoritesChangeList(id: $listId, name: $name, createdAt: $createdAt) { success }"
    "}"
)

CHANGE_ITEMS_FOR_FAVORITE_LIST = (
    "mutation ChangeItemsForFavoriteList($listId: String, $products: [FavoritesListItemInput!]!) {"
    "  favoritesChangeListItems(products: $products, listId: $listId) { success }"
    "}"
)

DELETE_FAVORITE_LIST = (
    "mutation DeleteFavoriteList($listId: String!) {"
    "  favoritesDeleteList(id: $listId) { success }"
    "}"
)

SHARE_FAVORITE_LIST = (
    "mutation ShareFavoriteList($listId: String!) {"
    "  shareFavoriteList(listId: $listId) { sharedFavoriteListId }"
    "}"
)

GET_PRODUCT_SUGGESTIONS_FOR_FAVORITE_LIST = (
    "query GetProductSuggestionsForFavoriteList($input: FavoritesSearchRelatedProductsInput!) {"
    "  favoritesSearchRelatedProducts(input: $input) {"
    "    productResults { searchProducts { product { __typename ...productFields } } }"
    "  }"
    "}"
    f"  {_PRODUCT_FIELDS}"
)

# ─── Stores ──────────────────────────────────────────────────────────────────

_STORE_FIELDS = (
    " fragment storeInfoFields on StoreV2 {"
    "  id name"
    "  address { street houseNumber houseNumberExtra postalCode city }"
    "}"
)

GET_STORES = (
    "query GetStores($input: SearchInput) {"
    "  storeSearchV2(input: $input) { __typename ...storeInfoFields }"
    "}"
    f"  {_STORE_FIELDS}"
)

GET_STORE_DETAILS = (
    "query GetStoreDetails($id: ID!) {"
    "  storeDetails(id: $id) { __typename ...storeInfoFields }"
    "}"
    f"  {_STORE_FIELDS}"
)

GET_STORE_DETAILS_BY_PATH = (
    "query GetStoreDetailsByPath($path: String!) {"
    "  storeDetailsByPath(path: $path) { __typename ...storeInfoFields }"
    "}"
    f"  {_STORE_FIELDS}"
)

GET_PLACE_SUGGESTIONS = (
    "query GetPlaceSuggestions($query: String!) {"
    "  getPlaceSuggestions(query: $query) {"
    "    displayLines geoLocation { lat long }"
    "  }"
    "}"
)

# ─── Content / CMS ──────────────────────────────────────────────────────────

GET_HOME_PAGE = (
    "query GetHomePage {"
    "  cmsHomePageApp {"
    "    content { __typename }"
    "  }"
    "}"
)

GET_WEEKDEALS = (
    "query GetWeekdeals($weekOffset: Int, $input: SearchWeekdealsProductsInput) {"
    "  weekdeals(weekOffset: $weekOffset) {"
    "    promotionProducts(input: $input) {"
    "      __typename"
    "    }"
    "    promotion { label startDate endDate }"
    "    nextPromotion { label }"
    "  }"
    "}"
)

GET_LEAFLET_URLS = (
    "query GetCmsLeafletUrls {"
    "  cmsLeafletUrls { nextWeekdeals presents weekdeals }"
    "}"
)

GET_CATEGORY_MENU = (
    "query GetCategoryMenu {"
    "  categoryMenu {"
    "    featuredLinks { title imageUrl href }"
    "    categories {"
    "      id name path level imageUrl"
    "      subCategories {"
    "        id name path level imageUrl"
    "        subCategories { id name path level imageUrl }"
    "      }"
    "    }"
    "  }"
    "}"
)

GET_NEW_PRODUCTS_PAGE = (
    "query GetNewProductsPage {"
    "  cmsNewPage { title content { __typename } }"
    "}"
)

GET_ONBOARDING_TILES = (
    "query GetOnboardingUspTiles {"
    "  onboardingApp { tiles { title imageUrl animationUrl } }"
    "}"
)

# ─── Loyalty Games ───────────────────────────────────────────────────────────

GET_ACTIVE_LOYALTY_CAMPAIGN = (
    "query GetActiveLoyaltyGameCampaign($gameType: LoyaltyGamesGameType!) {"
    "  loyaltyGamesActiveCampaign(gameType: $gameType) { __typename }"
    "}"
)

GET_TICKETS = (
    "query GetTickets($gameType: LoyaltyGamesGameType!) {"
    "  loyaltyGamesTickets(gameType: $gameType) { tickets { __typename } }"
    "}"
)

UPDATE_TICKET_STATE = (
    "mutation LoyaltyGamesUpdateTicketState($id: ID!, $state: UpdateTicketState!) {"
    "  loyaltyGamesUpdateTicketState(id: $id, state: $state)"
    "}"
)

GET_PARTICIPATE_QUESTION = (
    "query GetLoyaltyGamesParticipateQuestion($gameType: LoyaltyGamesGameType!) {"
    "  loyaltyGamesParticipateQuestion(gameType: $gameType) {"
    "    id questionText answers { id text }"
    "  }"
    "}"
)

WIN_YOUR_FAVORITES_STATUS = (
    "query WinYourFavoritesStatus {"
    "  loyaltyGamesWinYourFavoritesCampaignStatus {"
    "    userStatus {"
    "      submittedList {"
    "        submitDateTime"
    "        winnableAmount { value currency }"
    "        hasResult"
    "      }"
    "    }"
    "  }"
    "}"
)

# ─── Notifications ───────────────────────────────────────────────────────────

SUBSCRIBE = (
    "mutation Subscribe($name: String!, $deviceToken: String!) {"
    "  notificationsSubscribe(name: $name, deviceToken: $deviceToken)"
    "}"
)

UNSUBSCRIBE = (
    "mutation Unsubscribe($name: String!, $deviceToken: String!) {"
    "  notificationsUnsubscribe(name: $name, deviceToken: $deviceToken)"
    "}"
)

REGISTER_DEVICE = (
    "mutation RegisterDevice($deviceToken: String!) {"
    "  notificationsRegisterDevice(deviceToken: $deviceToken)"
    "}"
)

UNREGISTER_DEVICE = (
    "mutation UnregisterDevice($deviceToken: String!) {"
    "  notificationsUnregisterDevice(deviceToken: $deviceToken)"
    "}"
)

GET_SUBSCRIPTIONS = (
    "query GetSubscriptions($deviceToken: String!) {"
    "  notificationsSubscriptions(deviceToken: $deviceToken) {"
    "    subscriptions { name }"
    "  }"
    "}"
)

UPDATE_DEVICE_TOKEN = (
    "mutation UpdateDeviceToken($oldDeviceToken: String!, $newDeviceToken: String!) {"
    "  notificationsUpdateDeviceToken("
    "    oldDeviceToken: $oldDeviceToken, newDeviceToken: $newDeviceToken"
    "  )"
    "}"
)

RESUBSCRIBE = (
    "mutation Resubscribe($deviceToken: String!) {"
    "  notificationsResubscribe(deviceToken: $deviceToken)"
    "}"
)
